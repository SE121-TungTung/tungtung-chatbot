import os
import re
import json
from datetime import datetime
from uuid import uuid4
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.core.config import (
    QDRANT_URL,
    QDRANT_API_KEY,
    QDRANT_COLLECTION,
    EMBEDDING_MODEL,
    SUPPORTED_EMBEDDING_MODELS,
)

# Ngăn transformers tự sinh background thread gọi HuggingFace API khi chạy local
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VECTOR_DIR = os.path.join(BASE_DIR, "data", "vectors")
REGISTRY_FILE = os.path.join(VECTOR_DIR, "registry.json")
KB_DIR = os.path.join(BASE_DIR, "knowledge_base")

_embed_models: dict = {}
_bm25_cache_version: int = 0
_indexed_model_collections: set[str] = set()


def get_bm25_cache_version() -> int:
    return _bm25_cache_version


def bump_bm25_cache_version():
    global _bm25_cache_version
    _bm25_cache_version += 1


def resolve_embedding_model_name(model_key: str | None = None) -> str:
    if not model_key:
        return EMBEDDING_MODEL
    return SUPPORTED_EMBEDDING_MODELS.get(model_key, model_key)


def get_collection_name_for_model(model_key: str | None = None) -> str:
    resolved = resolve_embedding_model_name(model_key)
    if resolved == EMBEDDING_MODEL:
        return QDRANT_COLLECTION
    safe_suffix = re.sub(r"[^a-zA-Z0-9_]+", "_", resolved.lower()).strip("_")
    return f"{QDRANT_COLLECTION}__{safe_suffix}"


class OfflineDenseEmbedder:
    """
    Bộ nhúng vector 384 chiều dựa trên character + word n-gram L2-normalized projection
    (dùng làm baseline đối sánh hoặc fallback khi mô hình neural không khả dụng).
    """
    def __init__(self, dim: int = 384):
        self.dim = dim

    def get_sentence_embedding_dimension(self) -> int:
        return self.dim

    def encode(self, texts: list[str], **kwargs):
        import hashlib
        import math
        import unicodedata

        vectors = []
        for text in texts:
            vec = [0.0] * self.dim
            norm_text = unicodedata.normalize("NFC", (text or "").lower())
            words = re.findall(r"[a-z0-9àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]+", norm_text)
            features = list(words)
            for i in range(len(words) - 1):
                features.append(f"{words[i]}_{words[i+1]}")
            for w in words:
                if len(w) >= 4:
                    for j in range(len(w) - 2):
                        features.append(w[j:j+3])

            for feat in features:
                h = int(hashlib.md5(feat.encode("utf-8")).hexdigest()[:8], 16)
                idx = h % self.dim
                sign = 1.0 if (h & 1) == 0 else -1.0
                vec[idx] += sign

            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vec = [v / norm for v in vec]
            vectors.append(_VectorWrapper(vec))
        return vectors


class _VectorWrapper(list):
    def tolist(self):
        return list(self)


def get_embed_model(model_key: str | None = None):
    resolved = resolve_embedding_model_name(model_key)
    if resolved not in _embed_models:
        if resolved == "offline-ngram-384" or os.getenv("USE_FAST_OFFLINE_EMBEDDER", "0") == "1":
            _embed_models[resolved] = OfflineDenseEmbedder(dim=384)
            return _embed_models[resolved]
        try:
            from sentence_transformers import SentenceTransformer
            m = SentenceTransformer(resolved, local_files_only=True)
            if "phobert" in resolved.lower() or getattr(m, "max_seq_length", 512) > 256:
                m.max_seq_length = min(getattr(m, "max_seq_length", 256), 256)
            _embed_models[resolved] = m
        except Exception as e:
            print(f"Info: Falling back to OfflineDenseEmbedder (384-d) for '{resolved}' ({type(e).__name__})")
            _embed_models[resolved] = OfflineDenseEmbedder(dim=384)
    return _embed_models[resolved]


def get_model_dimension(model_key: str | None = None) -> int:
    model = get_embed_model(model_key)
    if hasattr(model, "get_embedding_dimension"):
        dim = model.get_embedding_dimension()
        if dim:
            return int(dim)
    if hasattr(model, "get_sentence_embedding_dimension"):
        dim = model.get_sentence_embedding_dimension()
        if dim:
            return int(dim)
    sample = model.encode(["test"])[0]
    return len(sample)


# Khởi tạo Qdrant Client
if QDRANT_URL:
    client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
else:
    qdrant_path = os.path.join(BASE_DIR, "data", "qdrant")
    os.makedirs(qdrant_path, exist_ok=True)
    client = QdrantClient(path=qdrant_path)


_query_embed_cache: dict[tuple[str, str], object] = {}


def get_embedding(text: str, model_key: str | None = None):
    """Chuyển văn bản thành vector theo đúng số chiều gốc của mô hình (có cache trên RAM)"""
    resolved = resolve_embedding_model_name(model_key)
    cache_key = (resolved, text)
    if cache_key not in _query_embed_cache:
        model = get_embed_model(model_key)
        _query_embed_cache[cache_key] = model.encode([text])[0]
    return _query_embed_cache[cache_key]


def init_collection(collection_name: str = QDRANT_COLLECTION, vector_size: int = 384):
    """Khởi tạo collection trong Qdrant nếu chưa tồn tại"""
    if not client.collection_exists(collection_name=collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def _ensure_dir():
    """Đảm bảo thư mục registry tồn tại"""
    if not os.path.exists(VECTOR_DIR):
        os.makedirs(VECTOR_DIR, exist_ok=True)


def add_to_vector_store(chunks: list[str], doc_metadata: dict):
    """
    Thêm (Upsert) chunks và metadata vào Qdrant.
    """
    if not chunks:
        return
    init_collection()

    embeddings = get_embed_model().encode(chunks)

    points = []
    for i, chunk in enumerate(chunks):
        point_id = str(uuid4())
        vec = embeddings[i]
        if len(vec) > 384:
            vec = vec[:384]
        payload = {
            "chunk": chunk,
            "chunk_index": i,
            "embedding_model": EMBEDDING_MODEL,
            **doc_metadata
        }
        points.append(
            PointStruct(
                id=point_id,
                vector=vec.tolist(),
                payload=payload
            )
        )

    client.upsert(
        collection_name=QDRANT_COLLECTION,
        wait=True,
        points=points
    )
    bump_bm25_cache_version()
    _indexed_model_collections.clear()
    print(f"Added {len(chunks)} chunks to Qdrant ({doc_metadata.get('filename', 'unknown')}).")


def get_all_stored_chunks(filter_category: str | None = None, filter_doc_id: str | None = None) -> list[dict]:
    """
    Lấy toàn bộ chunks cùng metadata từ Qdrant (phục vụ BM25 Okapi Sparse Search).
    """
    try:
        init_collection()
        must_conditions = []
        if filter_doc_id:
            must_conditions.append(FieldCondition(key="doc_id", match=MatchValue(value=filter_doc_id)))
        if filter_category:
            must_conditions.append(FieldCondition(key="doc_category", match=MatchValue(value=filter_category)))

        scroll_filter = Filter(must=must_conditions) if must_conditions else None
        records, _ = client.scroll(
            collection_name=QDRANT_COLLECTION,
            scroll_filter=scroll_filter,
            limit=10000,
            with_payload=True,
            with_vectors=False,
        )
        items = []
        for pt in records:
            payload = pt.payload or {}
            chunk_text = payload.get("chunk", "")
            if chunk_text:
                items.append({
                    "point_id": str(pt.id),
                    "content": chunk_text,
                    "filename": payload.get("filename", "unknown"),
                    "doc_id": payload.get("doc_id", "unknown"),
                    "doc_category": payload.get("doc_category", "business"),
                    "chunk_index": payload.get("chunk_index", 0),
                })
        return items
    except Exception as e:
        print(f"Error scrolling chunks from Qdrant: {e}")
        return []


def remove_document_chunks(doc_id: str):
    """
    Xóa tất cả chunks thuộc 1 document trong Qdrant.
    """
    init_collection()

    res = client.scroll(
        collection_name=QDRANT_COLLECTION,
        scroll_filter=Filter(
            must=[
                FieldCondition(
                    key="doc_id",
                    match=MatchValue(value=doc_id)
                )
            ]
        ),
        limit=10000,
        with_payload=False,
        with_vectors=False
    )
    removed_count = len(res[0])

    if removed_count > 0:
        client.delete(
            collection_name=QDRANT_COLLECTION,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="doc_id",
                        match=MatchValue(value=doc_id)
                    )
                ]
            )
        )
        bump_bm25_cache_version()

    return removed_count


# ─── Document Registry ────────────────────────────────────────────

def load_registry() -> list:
    """Load danh sách documents đã upload"""
    if not os.path.exists(REGISTRY_FILE):
        return []
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_registry(registry: list):
    """Lưu registry xuống file"""
    _ensure_dir()
    with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)


def register_document(filename: str, chunk_count: int, doc_category: str = "business", uploaded_by: str = "system") -> str:
    """
    Đăng ký document mới vào registry.
    """
    registry = load_registry()
    doc_id = str(uuid4())

    registry.append({
        "id": doc_id,
        "filename": filename,
        "chunk_count": chunk_count,
        "doc_category": doc_category,
        "uploaded_by": uploaded_by,
        "uploaded_at": datetime.now().isoformat(),
        "status": "active"
    })

    save_registry(registry)
    return doc_id


def unregister_document(doc_id: str) -> bool:
    """Đánh dấu document là archived"""
    registry = load_registry()
    found = False

    for doc in registry:
        if doc["id"] == doc_id:
            doc["status"] = "archived"
            doc["archived_at"] = datetime.now().isoformat()
            found = True
            break

    if found:
        save_registry(registry)
    return found


def get_active_documents() -> list:
    """Lấy danh sách documents đang active"""
    registry = load_registry()
    return [d for d in registry if d.get("status") == "active"]


def get_total_chunk_count() -> int:
    """Đếm tổng số chunks trong Qdrant"""
    try:
        init_collection()
        info = client.get_collection(collection_name=QDRANT_COLLECTION)
        return info.points_count
    except Exception:
        return 0


def ensure_knowledge_base_indexed(force_reindex: bool = False) -> int:
    """
    Đảm bảo toàn bộ tài liệu chuẩn hóa trong thư mục knowledge_base/ đã được index vào Qdrant
    bằng đúng mô hình neural EMBEDDING_MODEL hiện hành.
    """
    from app.rag.chunker import chunk_text

    if not os.path.exists(KB_DIR):
        return 0

    init_collection()
    kb_files = sorted([f for f in os.listdir(KB_DIR) if f.endswith(".md") or f.endswith(".txt")])
    if not kb_files:
        return get_total_chunk_count()

    # Kiểm tra xem các điểm thuộc system_corpus_v1 đã được nhúng bằng EMBEDDING_MODEL hiện tại chưa
    if not force_reindex:
        sample_pts, _ = client.scroll(
            collection_name=QDRANT_COLLECTION,
            scroll_filter=Filter(must=[FieldCondition(key="uploaded_by", match=MatchValue(value="system_corpus_v1"))]),
            limit=5,
            with_payload=True,
            with_vectors=False,
        )
        if sample_pts:
            sample_model = (sample_pts[0].payload or {}).get("embedding_model")
            if sample_model != EMBEDDING_MODEL:
                force_reindex = True

    active_docs = {d.get("filename"): d for d in get_active_documents()}
    existing_chunks = get_total_chunk_count()

    for fname in kb_files:
        if fname in active_docs and existing_chunks > 0 and not force_reindex:
            continue
        fpath = os.path.join(KB_DIR, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            text = f.read()
        if len(text.strip()) < 10:
            continue

        # Nếu tài liệu đã có trong registry nhưng cần re-embed lại vector neural chuẩn
        if fname in active_docs:
            doc_id = active_docs[fname]["id"]
            remove_document_chunks(doc_id)
            doc_category = active_docs[fname].get("doc_category", "business")
        else:
            doc_num = 0
            try:
                doc_num = int(fname.split("_")[0])
            except ValueError:
                pass
            doc_category = "learning" if doc_num >= 17 or "chien_thuat" in fname or "cam_nang" in fname else "business"
            chunks_tmp = chunk_text(text, chunk_size=750, overlap=120)
            doc_id = register_document(
                filename=fname,
                chunk_count=len(chunks_tmp),
                doc_category=doc_category,
                uploaded_by="system_corpus_v1"
            )

        chunks = chunk_text(text, chunk_size=750, overlap=120)
        doc_metadata = {
            "doc_id": doc_id,
            "filename": fname,
            "uploaded_by": "system_corpus_v1",
            "uploaded_at": datetime.now().isoformat(),
            "doc_category": doc_category
        }
        add_to_vector_store(chunks, doc_metadata)

    return get_total_chunk_count()


def ensure_model_collection_indexed(model_key: str | None = None) -> str:
    """
    Đảm bảo collection riêng cho một mô hình embedding (vd: vinai/phobert-base-v2 768-d,
    offline-ngram-384 384-d) đã được khởi tạo và nạp đầy đủ các chunk hiện hành theo đúng số chiều gốc.
    """
    ensure_knowledge_base_indexed()
    resolved = resolve_embedding_model_name(model_key)
    collection_name = get_collection_name_for_model(model_key)
    if collection_name == QDRANT_COLLECTION:
        return QDRANT_COLLECTION

    if collection_name in _indexed_model_collections and client.collection_exists(collection_name=collection_name):
        return collection_name

    base_chunks = get_all_stored_chunks()
    if not base_chunks:
        return QDRANT_COLLECTION

    dim = get_model_dimension(model_key)
    if client.collection_exists(collection_name=collection_name):
        existing_pts, _ = client.scroll(
            collection_name=collection_name,
            limit=10000,
            with_payload=False,
            with_vectors=False,
        )
        existing_ids = {str(p.id) for p in existing_pts}
        base_ids = {item["point_id"] for item in base_chunks}
        stale_ids = list(existing_ids - base_ids)
        if stale_ids:
            client.delete(collection_name=collection_name, points_selector=stale_ids)
            existing_ids -= set(stale_ids)
        if existing_ids == base_ids:
            _indexed_model_collections.add(collection_name)
            return collection_name
    else:
        init_collection(collection_name=collection_name, vector_size=dim)
    model = get_embed_model(model_key)
    texts = [item["content"] for item in base_chunks]
    embeddings = model.encode(texts)

    points = []
    for item, vec in zip(base_chunks, embeddings):
        points.append(
            PointStruct(
                id=item["point_id"],
                vector=vec.tolist(),
                payload={
                    "chunk": item["content"],
                    "chunk_index": item.get("chunk_index", 0),
                    "filename": item["filename"],
                    "doc_id": item["doc_id"],
                    "doc_category": item["doc_category"],
                    "embedding_model": resolved,
                },
            )
        )

    client.upsert(collection_name=collection_name, wait=True, points=points)
    _indexed_model_collections.add(collection_name)
    print(f"Indexed {len(points)} chunks into '{collection_name}' (dim={dim}, model={resolved}).")
    return collection_name


# ─── Legacy compatibility ─────────────────────────────────────────

def save_vector_store(chunks: list[str]):
    """
    [DEPRECATED] Tương thích ngược.
    """
    doc_metadata = {
        "doc_id": str(uuid4()),
        "filename": "legacy_upload",
        "doc_category": "business",
        "uploaded_by": "system",
        "uploaded_at": datetime.now().isoformat()
    }
    add_to_vector_store(chunks, doc_metadata)
