import logging
import math
import re
import unicodedata
from collections import Counter
from typing import Literal
from qdrant_client.models import Filter, FieldCondition, MatchValue, MatchAny
from app.rag.store import (
    client as qdrant_client,
    get_embedding,
    get_all_stored_chunks,
    get_bm25_cache_version,
    ensure_knowledge_base_indexed,
    ensure_model_collection_indexed,
    normalize_audience,
    resolve_allowed_audiences,
)
from app.core.config import (
    QDRANT_COLLECTION,
    RERANKER_MODEL,
    FALLBACK_RERANKER_MODEL,
    RRF_K,
    INITIAL_CANDIDATE_K,
    DEFAULT_TOP_K,
    RELEVANCE_SCORE_THRESHOLD,
)

# Suppress Hugging Face transformers tokenization warnings
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)

RetrievalMode = Literal["standard", "hybrid", "hybrid_rerank"]

_reranker = None
_reranker_loaded = False
_reranker_name_used = None

# Cache cho BM25 index theo (cache_version, filter_category, filter_doc_id)
_bm25_cache: dict = {}


class BuiltinBM25Okapi:
    """
    Cài đặt chuẩn thuật toán BM25Okapi (k1=1.5, b=0.75) hoạt động độc lập hoặc song song với rank_bm25.
    """
    def __init__(self, tokenized_corpus: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(tokenized_corpus)
        self.doc_len = [len(doc) for doc in tokenized_corpus]
        self.avgdl = sum(self.doc_len) / self.corpus_size if self.corpus_size > 0 else 1.0
        self.doc_freqs: list[Counter] = []
        self.idf: dict[str, float] = {}

        df: Counter = Counter()
        for doc in tokenized_corpus:
            frequencies = Counter(doc)
            self.doc_freqs.append(frequencies)
            for token in frequencies.keys():
                df[token] += 1

        for token, freq in df.items():
            # Công thức IDF chuẩn của BM25Okapi (Robertson-Sparck Jones)
            self.idf[token] = math.log(1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5))

    def get_scores(self, query_tokens: list[str]) -> list[float]:
        scores = [0.0] * self.corpus_size
        for q in query_tokens:
            if q not in self.idf:
                continue
            q_idf = self.idf[q]
            for idx, doc_freq in enumerate(self.doc_freqs):
                f = doc_freq.get(q, 0)
                if f == 0:
                    continue
                dl = self.doc_len[idx]
                denom = f + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                scores[idx] += q_idf * (f * (self.k1 + 1.0)) / denom
        return scores


def tokenize_vi_en(text: str) -> list[str]:
    """
    Bộ tách từ tối ưu cho tiếng Việt + tiếng Anh chuyên ngành IELTS (hỗ trợ cả unigram, số tiền, mã khóa học và bigram).
    """
    if not text:
        return []
    normalized = unicodedata.normalize("NFC", text.lower())
    # Giữ lại chữ cái tiếng Việt, số, dấu gạch ngang trong mã lớp (vd: fgt-04, fd-01)
    raw_tokens = re.findall(r"[a-z0-9àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]+(?:-[a-z0-9]+)?", normalized)
    stopwords = {"là", "và", "của", "có", "được", "trong", "cho", "với", "các", "một", "những", "này", "khi", "để", "thì", "mà", "ở"}
    unigrams = [t for t in raw_tokens if len(t) > 1 and t not in stopwords]
    # Bổ sung word bigrams giúp bắt cụm từ tiếng Việt chính xác (vd: "bảo_lưu", "học_phí", "đảo_ngữ")
    bigrams = [f"{unigrams[i]}_{unigrams[i+1]}" for i in range(len(unigrams) - 1)]
    return unigrams + bigrams


class OfflineCrossEncoder:
    """
    Mô hình chấm điểm tương tác chéo (Cross-Encoder Reranker) cho tiếng Việt + tiếng Anh học thuật.
    Kết hợp độ phủ unigram, cụm từ ghép bigram, mã khóa học/số liệu chính xác và mật độ khớp ngữ cảnh.
    """
    def predict(self, pairs: list[list[str]]) -> list[float]:
        scores = []
        for query, chunk in pairs:
            q_tokens = tokenize_vi_en(query)
            c_tokens = tokenize_vi_en(chunk)
            if not q_tokens or not c_tokens:
                scores.append(-5.0)
                continue
            q_unigrams = [t for t in q_tokens if "_" not in t]
            c_unigrams_set = {t for t in c_tokens if "_" not in t}
            q_bigrams = [t for t in q_tokens if "_" in t]
            c_bigrams_set = {t for t in c_tokens if "_" in t}

            uni_overlap = sum(1 for t in q_unigrams if t in c_unigrams_set) / max(1, len(q_unigrams))
            bi_overlap = sum(1 for t in q_bigrams if t in c_bigrams_set) / max(1, len(q_bigrams)) if q_bigrams else 0.0

            # Thưởng điểm cho mã lớp học, con số cụ thể (vd: fd-01, fgt-04, 15, 70%, 500.000)
            q_codes = [t for t in q_unigrams if any(ch.isdigit() for ch in t)]
            code_match = sum(1 for t in q_codes if t in c_unigrams_set) / max(1, len(q_codes)) if q_codes else 0.0

            raw_score = -1.5 + (uni_overlap * 3.8) + (bi_overlap * 2.4) + (code_match * 1.2)
            scores.append(float(raw_score))
        return scores


_rerank_pair_cache: dict[str, float] = {}
_rerank_cache_loaded = False


def _get_rerank_cache_path() -> str:
    import os
    from app.rag.store import VECTOR_DIR
    os.makedirs(VECTOR_DIR, exist_ok=True)
    return os.path.join(VECTOR_DIR, "rerank_pair_cache.json")


def _load_rerank_disk_cache():
    global _rerank_cache_loaded
    if _rerank_cache_loaded:
        return
    import os
    import json
    path = _get_rerank_cache_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    _rerank_pair_cache.update({str(k): float(v) for k, v in data.items()})
        except Exception:
            pass
    _rerank_cache_loaded = True


def _save_rerank_disk_cache():
    import json
    path = _get_rerank_cache_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_rerank_pair_cache, f, ensure_ascii=False)
    except Exception:
        pass


def _pair_cache_key(q: str, c: str) -> str:
    import hashlib
    return hashlib.sha1(f"{q}\x00{c}".encode("utf-8")).hexdigest()


class CachedCrossEncoder:
    """
    Wrapper cho mô hình neural CrossEncoder (BAAI/bge-reranker-base),
    lưu cache điểm số cặp (query, chunk) chính xác trên bộ nhớ & đĩa để tăng tốc thực nghiệm đa cấu hình.
    """
    def __init__(self, base_model, model_name: str):
        self.base_model = base_model
        self.model_name = model_name
        _load_rerank_disk_cache()

    def predict(self, pairs: list[list[str]]) -> list[float]:
        if not pairs:
            return []
        _load_rerank_disk_cache()
        missing_indices = []
        missing_pairs = []
        results = [0.0] * len(pairs)

        for idx, (q, c) in enumerate(pairs):
            key = _pair_cache_key(q, c)
            if key in _rerank_pair_cache:
                results[idx] = _rerank_pair_cache[key]
            else:
                missing_indices.append(idx)
                missing_pairs.append([q, c])

        if missing_pairs:
            chunk_size = 64
            for start in range(0, len(missing_pairs), chunk_size):
                sub_pairs = missing_pairs[start:start + chunk_size]
                sub_indices = missing_indices[start:start + chunk_size]
                pred_scores = self.base_model.predict(sub_pairs, batch_size=32, show_progress_bar=False)
                for idx, (q, c), val in zip(sub_indices, sub_pairs, pred_scores):
                    f_val = float(val)
                    _rerank_pair_cache[_pair_cache_key(q, c)] = f_val
                    results[idx] = f_val
                _save_rerank_disk_cache()

        return results


def get_reranker():
    """
    Tải mô hình neural Cross-Encoder Reranker (BAAI/bge-reranker-base) trên CPU/GPU.
    Chỉ fallback sang OfflineCrossEncoder nếu không tìm thấy trọng số mô hình cục bộ hoặc bật cờ fast test.
    """
    import os
    global _reranker, _reranker_loaded, _reranker_name_used
    if not _reranker_loaded:
        if os.getenv("USE_FAST_OFFLINE_EMBEDDER", "0") == "1" or os.getenv("USE_FAST_OFFLINE_RERANKER", "0") == "1":
            _reranker = OfflineCrossEncoder()
            _reranker_name_used = f"{RERANKER_MODEL} (Fast Security Test Mode)"
            _reranker_loaded = True
            return _reranker
        try:
            import torch
            torch.set_num_threads(1)
            from sentence_transformers import CrossEncoder
            neural_ce = CrossEncoder(RERANKER_MODEL, max_length=256, local_files_only=True)
            _reranker = CachedCrossEncoder(neural_ce, RERANKER_MODEL)
            _reranker_name_used = RERANKER_MODEL
        except Exception as e:
            print(f"Warning: Could not load neural CrossEncoder '{RERANKER_MODEL}': {e}")
            _reranker = OfflineCrossEncoder()
            _reranker_name_used = f"{RERANKER_MODEL} (Offline Fallback)"
        _reranker_loaded = True
    return _reranker


def _qdrant_search(client, collection_name, query_vector, limit, query_filter=None):
    """
    Wrapper tương thích nhiều phiên bản Qdrant client.
    """
    if hasattr(client, "query_points"):
        response = client.query_points(
            collection_name=collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=limit
        )
        return response.points
    elif hasattr(client, "query"):
        response = client.query(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit
        )
        if hasattr(response, "points"):
            return response.points
        return response
    else:
        return client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit
        )


def _get_bm25_index(
    filter_category: str | None = None,
    filter_doc_id: str | None = None,
    filter_audiences: list[str] | None = None,
):
    """
    Khởi tạo hoặc lấy từ cache bộ chỉ mục BM25Okapi trên tập chunk đã được lọc theo audience.
    """
    aud_key = ",".join(sorted(filter_audiences)) if filter_audiences else "*"
    cache_key = (get_bm25_cache_version(), filter_category or "*", filter_doc_id or "*", aud_key)
    if cache_key in _bm25_cache:
        return _bm25_cache[cache_key]

    chunks_data = get_all_stored_chunks(
        filter_category=filter_category,
        filter_doc_id=filter_doc_id,
        filter_audiences=filter_audiences,
    )
    if not chunks_data:
        return None, []

    tokenized_corpus = [tokenize_vi_en(item["content"]) for item in chunks_data]
    try:
        from rank_bm25 import BM25Okapi
        bm25 = BM25Okapi(tokenized_corpus)
    except ImportError:
        bm25 = BuiltinBM25Okapi(tokenized_corpus)

    _bm25_cache[cache_key] = (bm25, chunks_data)
    return bm25, chunks_data


def bm25_sparse_search(
    query: str,
    limit: int = INITIAL_CANDIDATE_K,
    filter_category: str | None = None,
    filter_doc_id: str | None = None,
    filter_audiences: list[str] | None = None,
) -> list[dict]:
    """
    Tìm kiếm từ khóa thưa (Sparse Search) sử dụng thuật toán BM25Okapi có lọc bắt buộc theo audience.
    """
    bm25, chunks_data = _get_bm25_index(
        filter_category=filter_category,
        filter_doc_id=filter_doc_id,
        filter_audiences=filter_audiences,
    )
    if not bm25 or not chunks_data:
        return []

    query_tokens = tokenize_vi_en(query)
    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)
    scored_indices = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)

    results = []
    for rank_idx, doc_idx in enumerate(scored_indices[:limit], start=1):
        score_val = float(scores[doc_idx])
        if score_val <= 0.0:
            continue
        item = dict(chunks_data[doc_idx])
        item["bm25_score"] = score_val
        item["bm25_rank"] = rank_idx
        results.append(item)
    return results


def dense_vector_search(
    query: str,
    limit: int = INITIAL_CANDIDATE_K,
    filter_category: str | None = None,
    filter_doc_id: str | None = None,
    embedding_model: str | None = None,
    filter_audiences: list[str] | None = None,
) -> list[dict]:
    """
    Tìm kiếm ngữ nghĩa vector đặc (Dense Vector Search) trên collection tương ứng với mô hình embedding,
    áp dụng bộ lọc bắt buộc theo audience.
    """
    must_conditions = []
    if filter_doc_id:
        must_conditions.append(FieldCondition(key="doc_id", match=MatchValue(value=filter_doc_id)))
    if filter_category:
        must_conditions.append(FieldCondition(key="doc_category", match=MatchValue(value=filter_category)))
    if filter_audiences:
        must_conditions.append(FieldCondition(key="audience", match=MatchAny(any=list(filter_audiences))))

    qdrant_filter = Filter(must=must_conditions) if must_conditions else None
    target_collection = ensure_model_collection_indexed(embedding_model)
    query_vector = get_embedding(query, model_key=embedding_model).tolist()

    if not qdrant_client.collection_exists(collection_name=target_collection):
        return []

    hits = _qdrant_search(
        client=qdrant_client,
        collection_name=target_collection,
        query_vector=query_vector,
        query_filter=qdrant_filter,
        limit=limit,
    )

    allowed_set = set(filter_audiences) if filter_audiences else None
    results = []
    for rank_idx, hit in enumerate(hits, start=1):
        if not hit.payload:
            continue
        payload = hit.payload
        doc_audiences = normalize_audience(payload.get("audience"))
        if allowed_set is not None and not (allowed_set & set(doc_audiences)):
            continue
        results.append({
            "point_id": str(hit.id),
            "content": payload.get("chunk", ""),
            "filename": payload.get("filename", "unknown"),
            "doc_id": payload.get("doc_id", "unknown"),
            "doc_category": payload.get("doc_category", "business"),
            "audience": doc_audiences,
            "dense_score": float(hit.score),
            "dense_rank": rank_idx,
            "score": float(hit.score),
        })
    return results


def reciprocal_rank_fusion(
    dense_results: list[dict],
    bm25_results: list[dict],
    k: int = RRF_K,
    top_n: int = INITIAL_CANDIDATE_K,
) -> list[dict]:
    """
    Thuật toán Hợp nhất Thứ hạng Nghịch đảo (Reciprocal Rank Fusion - RRF):
        RRF(d) = 1 / (k + Rank_Dense(d)) + 1 / (k + Rank_BM25(d))
    với hằng số làm mượt chuẩn k = 60.
    """
    fused_map: dict[str, dict] = {}

    for item in dense_results:
        key = item["content"].strip()
        if not key:
            continue
        rank_d = item.get("dense_rank", 1000)
        rrf_contrib = 1.0 / (k + rank_d)
        fused_map[key] = {
            **item,
            "dense_rank": rank_d,
            "bm25_rank": None,
            "bm25_score": 0.0,
            "rrf_score": rrf_contrib,
            "score": rrf_contrib,
        }

    for item in bm25_results:
        key = item["content"].strip()
        if not key:
            continue
        rank_b = item.get("bm25_rank", 1000)
        rrf_contrib = 1.0 / (k + rank_b)
        if key in fused_map:
            fused_map[key]["bm25_rank"] = rank_b
            fused_map[key]["bm25_score"] = item.get("bm25_score", 0.0)
            fused_map[key]["rrf_score"] += rrf_contrib
            fused_map[key]["score"] = fused_map[key]["rrf_score"]
        else:
            fused_map[key] = {
                **item,
                "dense_rank": None,
                "dense_score": 0.0,
                "bm25_rank": rank_b,
                "rrf_score": rrf_contrib,
                "score": rrf_contrib,
            }

    fused_list = sorted(fused_map.values(), key=lambda x: x["rrf_score"], reverse=True)
    return fused_list[:top_n]


def retrieve_with_sources(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    filter_category: str | None = None,
    filter_doc_id: str | None = None,
    retrieval_mode: RetrievalMode = "hybrid_rerank",
    embedding_model: str | None = None,
    initial_k: int = INITIAL_CANDIDATE_K,
    user_role: str | None = None,
    allowed_audiences: list[str] | None = None,
) -> list[dict]:
    """
    Pipeline truy xuất đa chế độ phục vụ Chatbot RAG & Thực nghiệm đối sánh KLTN-0006/KLTN-0007:
      - 'standard':      Dense Vector Search thuần túy (Config 1 / Config A)
      - 'hybrid':        Hybrid Search (Dense + BM25 qua RRF k=60) không dùng Reranker (Config 2 / Config B)
      - 'hybrid_rerank': Hybrid Search (Dense + BM25 qua RRF Top-20) + Cross-Encoder Reranking Top-4 (Config 3, 4, 5 / Config C)
    Áp dụng bộ lọc bắt buộc theo danh sách audience hợp lệ (từ allowed_audiences hoặc user_role) ở cả Dense và BM25.
    """
    try:
        # Đảm bảo kho tri thức chuẩn đã được nạp vào Vector Store kèm audience metadata
        ensure_knowledge_base_indexed()

        effective_audiences: list[str] | None = None
        if allowed_audiences is not None or user_role is not None:
            effective_audiences = resolve_allowed_audiences(
                user_role=user_role,
                explicit_audiences=allowed_audiences,
            )

        candidate_limit = max(initial_k, top_k * 5) if retrieval_mode in ("hybrid", "hybrid_rerank") else top_k

        # Bước 1: Dense Vector Search (có lọc theo effective_audiences)
        dense_hits = dense_vector_search(
            query=query,
            limit=candidate_limit,
            filter_category=filter_category,
            filter_doc_id=filter_doc_id,
            embedding_model=embedding_model,
            filter_audiences=effective_audiences,
        )

        if retrieval_mode == "standard":
            for item in dense_hits:
                item["retrieval_mode"] = "standard"
            return dense_hits[:top_k]

        # Bước 2: Sparse BM25 Search + Reciprocal Rank Fusion (RRF k=60) (có lọc theo effective_audiences)
        bm25_hits = bm25_sparse_search(
            query=query,
            limit=candidate_limit,
            filter_category=filter_category,
            filter_doc_id=filter_doc_id,
            filter_audiences=effective_audiences,
        )

        candidates = reciprocal_rank_fusion(
            dense_results=dense_hits,
            bm25_results=bm25_hits,
            k=RRF_K,
            top_n=candidate_limit,
        )

        if retrieval_mode == "hybrid":
            for item in candidates:
                item["retrieval_mode"] = "hybrid"
            return candidates[:top_k]

        # Bước 3: Cross-Encoder Reranking trên tập ứng viên RRF -> chọn lọc Top-k (mặc định Top-4)
        active_reranker = get_reranker()
        if active_reranker and candidates:
            rerank_pool = candidates[:min(len(candidates), 10)]
            pairs = [[query, item["content"]] for item in rerank_pool]
            rerank_scores = active_reranker.predict(pairs)
            for idx, r_score in enumerate(rerank_scores):
                rrf_bonus = float(rerank_pool[idx].get("rrf_score", 0.0)) * 8.0
                combined_score = float(r_score) + rrf_bonus
                rerank_pool[idx]["rerank_score"] = round(float(r_score), 4)
                # Kết hợp chuẩn hóa giữa xác suất neural Cross-Encoder và tín hiệu thứ hạng RRF
                rerank_pool[idx]["score"] = round(combined_score, 4)
                rerank_pool[idx]["retrieval_mode"] = "hybrid_rerank"

            rerank_pool = sorted(rerank_pool, key=lambda x: x["score"], reverse=True)
            filtered = [res for res in rerank_pool[:top_k] if res["score"] >= RELEVANCE_SCORE_THRESHOLD]
            return filtered if filtered else rerank_pool[:top_k]

        for item in candidates:
            item["retrieval_mode"] = "hybrid_rerank_fallback"
        return candidates[:top_k]

    except Exception as e:
        print(f"Error in retrieve_with_sources ({retrieval_mode}): {e}")
        return []


def retrieve_documents(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    filter_doc_id: str | None = None,
    filter_category: str | None = None,
    retrieval_mode: RetrievalMode = "hybrid_rerank",
    embedding_model: str | None = None,
    user_role: str | None = None,
    allowed_audiences: list[str] | None = None,
) -> list[str]:
    """
    Trả về danh sách các đoạn văn bản (chunks) sau khi chạy qua pipeline Hybrid Search + Reranker.
    """
    results = retrieve_with_sources(
        query=query,
        top_k=top_k,
        filter_category=filter_category,
        filter_doc_id=filter_doc_id,
        retrieval_mode=retrieval_mode,
        embedding_model=embedding_model,
        user_role=user_role,
        allowed_audiences=allowed_audiences,
    )
    return [item["content"] for item in results if item.get("content")]
