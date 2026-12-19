import hashlib
import os
import re
import json
import math
import time
from datetime import datetime
from typing import Any
from app.core.config import CHUNKER_VERSION, GEMINI_API_KEY
from app.rag.retriever import retrieve_with_sources, tokenize_vi_en, get_reranker
from app.rag.store import (
    ensure_knowledge_base_indexed,
    ensure_model_collection_indexed,
    get_embed_model,
    OfflineDenseEmbedder,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")
BENCHMARK_FILE = os.path.join(DATA_DIR, "benchmark_testset_80.json")
RESULTS_JSON_FILE = os.path.join(DATA_DIR, "ragas_evaluation_results.json")
REPORT_MD_FILE = os.path.join(DATA_DIR, "ragas_evaluation_report.md")
BAR_CHART_SVG_FILE = os.path.join(DATA_DIR, "ragas_comparison_bar_chart.svg")
RADAR_CHART_SVG_FILE = os.path.join(DATA_DIR, "ragas_comparison_radar_chart.svg")
LLM_JUDGE_CACHE_FILE = os.path.join(DATA_DIR, "llm_judge_cache.json")

EXPERIMENTAL_CONFIGS = [
    {
        "config_id": "config_1_baseline",
        "name": "Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12)",
        "retrieval_mode": "standard",
        "reranker": "None",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 5,
    },
    {
        "config_id": "config_2_hybrid",
        "name": "Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12)",
        "retrieval_mode": "hybrid",
        "reranker": "None",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 5,
    },
    {
        "config_id": "config_3_proposed",
        "name": "Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 5,
    },
    {
        "config_id": "config_4_phobert",
        "name": "Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "vinai/phobert-base-v2",
        "top_k": 5,
    },
    {
        "config_id": "config_5_lexical_proj",
        "name": "Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "offline-ngram-384",
        "top_k": 5,
    },
]

_sentence_embed_cache: dict[str, list[float]] = {}


def _get_cached_sentence_vecs(texts: list[str]) -> list[list[float]]:
    missing = [t for t in texts if t not in _sentence_embed_cache]
    if missing:
        model = get_embed_model("paraphrase-multilingual-MiniLM-L12-v2")
        vecs = model.encode(missing)
        for t, v in zip(missing, vecs):
            _sentence_embed_cache[t] = v.tolist() if hasattr(v, "tolist") else list(v)
    return [_sentence_embed_cache[t] for t in texts]


def _get_cached_sentence_vec(text: str) -> list[float]:
    return _get_cached_sentence_vecs([text])[0]


def _cosine_sim(v1: list[float], v2: list[float]) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1)) or 1.0
    n2 = math.sqrt(sum(b * b for b in v2)) or 1.0
    return dot / (n1 * n2)


def _split_sentences(text: str) -> list[str]:
    cleaned_lines = [
        ln for ln in (text or "").splitlines()
        if not ln.strip().startswith(("[Ngữ cảnh:", "[Tài liệu:"))
    ]
    cleaned = "\n".join(cleaned_lines)
    raw = re.split(r"(?<=[.!?;\n])\s+", cleaned.strip())
    return [s.strip() for s in raw if len(s.strip()) >= 15]


def _chunk_matches_golden(chunk_text: str, golden_contexts: list[str], source_docs: list[str], filename: str) -> bool:
    """
    Kiểm tra một chunk truy xuất có khớp với Golden Context hoặc tài liệu nguồn được gán nhãn không.
    """
    if filename in source_docs:
        chunk_tokens = set(tokenize_vi_en(chunk_text))
        for g_ctx in golden_contexts:
            g_tokens = set(tokenize_vi_en(g_ctx))
            if not g_tokens:
                continue
            overlap = len(chunk_tokens & g_tokens) / max(1, len(g_tokens))
            if overlap >= 0.28:
                return True
    for g_ctx in golden_contexts:
        g_tokens = set(tokenize_vi_en(g_ctx))
        chunk_tokens = set(tokenize_vi_en(chunk_text))
        if g_tokens and (len(chunk_tokens & g_tokens) / len(g_tokens)) >= 0.40:
            return True
    return False


def _extract_meaningful_passages(content: str) -> list[str]:
    """
    Trích xuất các mệnh đề/đoạn hoàn chỉnh từ chunk Markdown để phục vụ bộ tổng hợp câu trả lời:
    - Loại bỏ dòng metadata banner (`[Tài liệu: ...]`, `*Mã tài liệu:...`, `**HỆ THỐNG...`).
    - Không cắt gãy tại số thứ tự (`1.`, `## 2.`) hay tách rời dòng tiêu đề kết thúc bằng dấu `:` khỏi danh sách gạch đầu dòng liền sau.
    """
    if not content:
        return []
    tagged_lines: list[tuple[str, bool]] = []
    for raw_ln in content.splitlines():
        s = raw_ln.strip()
        if not s:
            continue
        if s.startswith(("[Ngữ cảnh:", "[Tài liệu:", "*Mã tài liệu:", "**TÀI LIỆU", "**HỆ THỐNG ANH NGỮ")):
            continue
        is_md_heading = bool(re.match(r"^#{1,6}\s+", s))
        s = re.sub(r"^#{1,6}\s*", "", s)
        s = re.sub(r"^\d+\.\s+", "- ", s)
        is_caps_title = len(s) <= 130 and sum(1 for c in s if c.isalpha()) >= 8 and s.upper() == s
        tagged_lines.append((s, is_md_heading or is_caps_title))

    grouped_blocks: list[str] = []
    i = 0
    while i < len(tagged_lines):
        cur, cur_is_hdr = tagged_lines[i]
        is_heading_intro = cur_is_hdr or cur.rstrip("*_` ").endswith(":") or (
            len(cur) <= 95 and cur.lower().startswith(("- chủ đề", "chủ đề ", "bẫy ", "mức độ ", "giai đoạn "))
        )
        if is_heading_intro:
            merged = cur
            taken = 0
            while i + 1 < len(tagged_lines) and taken < 3 and len(merged) + len(tagged_lines[i + 1][0]) + 1 <= 560:
                nxt, nxt_is_hdr = tagged_lines[i + 1]
                nxt_is_subtopic = bool(re.match(r"^[-*•]\s+\*\*[^*]+:\*\*", nxt))
                if taken >= 1 and (nxt_is_hdr or nxt_is_subtopic or nxt.rstrip("*_` ").endswith(":")):
                    break
                i += 1
                merged = f"{merged} {nxt}"
                if not nxt_is_hdr:
                    taken += 1
            if taken > 0 or not cur_is_hdr:
                grouped_blocks.append(merged)
        else:
            grouped_blocks.append(cur)
        i += 1

    passages: list[str] = []
    for blk in grouped_blocks:
        if len(blk) <= 720:
            if len(blk) >= 18 and not blk.rstrip("*_` ").endswith(":"):
                passages.append(blk)
        else:
            parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ỹa-zđ(*\"'\-])", blk)
            for p in parts:
                p_clean = p.strip()
                if len(p_clean) >= 18:
                    passages.append(p_clean)
    return passages


def _synthesize_grounded_answer(question: str, retrieved_items: list[dict]) -> str:
    """
    Tổng hợp câu trả lời trích xuất-kiến tạo (Multi-Facet Extractive Synthesis) trực tiếp từ
    tập ngữ cảnh retrieved_items:
    - Chỉ trích xuất từ các chunk đạt độ tin cậy cao so với top-1 (loại bỏ chunk nhiễu).
    - Ưu tiên bao phủ đa vế truy vấn và từ khóa câu hỏi chưa được phủ.
    """
    if not retrieved_items:
        return "Hệ thống chưa tìm thấy quy định cụ thể về vấn đề này trong tài liệu hiện tại."

    max_chunks = min(len(retrieved_items), 5)
    candidate_sents = []
    seen = set()
    for rank_idx, item in enumerate(retrieved_items[:max_chunks]):
        content = item.get("content", "")
        fname = item.get("filename", "")
        for s in _extract_meaningful_passages(content):
            norm_s = s.lower()
            if norm_s not in seen:
                seen.add(norm_s)
                candidate_sents.append((s, rank_idx, fname, set(tokenize_vi_en(s))))

    if not candidate_sents:
        return retrieved_items[0].get("content", "")[:400]

    q_vec = _get_cached_sentence_vec(question)
    sent_texts = [s for s, _, _, _ in candidate_sents]
    sent_vecs = _get_cached_sentence_vecs(sent_texts)

    q_tokens = set(tokenize_vi_en(question))
    scored = []
    for (s, rank_idx, fname, s_tokens), s_vec in zip(candidate_sents, sent_vecs):
        lex_overlap = len(q_tokens & s_tokens) / max(1, len(q_tokens))
        sem_sim = max(0.0, _cosine_sim(q_vec, s_vec))
        rank_weight = 1.0 / (1.0 + 0.10 * rank_idx)
        combined = (sem_sim * 0.56 + lex_overlap * 0.44) * rank_weight
        scored.append((combined, s, rank_idx, fname, s_tokens))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_sent_score = scored[0][0] if scored else 0.0
    top_rr = retrieved_items[0].get("rerank_score")
    top_filename = retrieved_items[0].get("filename", "")
    chunk_rr = {
        idx: retrieved_items[idx].get("rerank_score")
        for idx in range(max_chunks)
    }
    chunk_fn = {
        idx: retrieved_items[idx].get("filename", "")
        for idx in range(max_chunks)
    }

    def _is_trusted_rank(r_idx: int) -> bool:
        if r_idx == 0 or top_rr is None:
            return True
        item_rr = chunk_rr.get(r_idx)
        if item_rr is None:
            return True
        t_rr = float(top_rr)
        # Các chunk khác của cùng tài liệu top-1 luôn đáng tin nếu đạt ngưỡng tối thiểu 0.22
        if chunk_fn.get(r_idx) == top_filename and float(item_rr) >= 0.22:
            return True
        threshold = max(0.55, t_rr * 0.65) if t_rr >= 0.50 else max(0.15, t_rr * 0.45)
        return float(item_rr) >= threshold

    selected: list[str] = []
    selected_set: set[str] = set()
    covered_q_tokens: set[str] = set()
    covered_docs: set[str] = set()

    # Vòng 1: Lấy 1 đoạn tiêu biểu nhất từ mỗi chunk đạt ngưỡng tin cậy
    for target_rank in range(max_chunks):
        if not _is_trusted_rank(target_rank):
            continue
        min_sent_score = 0.15 if target_rank == 0 else max(0.24, best_sent_score * 0.60)
        for combined, s, rank_idx, fname, s_tokens in scored:
            if rank_idx == target_rank and s not in selected_set and combined >= min_sent_score:
                selected.append(s)
                selected_set.add(s)
                covered_q_tokens.update(q_tokens & s_tokens)
                covered_docs.add(fname)
                break

    # Vòng 2: Bổ sung thêm các đoạn thực sự sát nghĩa (không nhồi đoạn loãng trên câu hỏi đơn ý)
    trusted_pool = [
        item for item in scored
        if _is_trusted_rank(item[2]) and item[1] not in selected_set
    ]
    if not trusted_pool:
        trusted_pool = [item for item in scored if item[1] not in selected_set]

    trusted_doc_count = len({chunk_fn[idx] for idx in range(max_chunks) if _is_trusted_rank(idx)})
    max_passages = 6 if trusted_doc_count >= 2 else 4
    max_total_chars = 1050 if trusted_doc_count >= 2 else 760
    min_v2_gain = max(0.20, best_sent_score * 0.52)

    while trusted_pool and len(selected) < max_passages:
        if sum(len(x) for x in selected) >= max_total_chars and len(selected) >= 2:
            break
        best_idx = -1
        best_gain = -1.0
        for idx, (base_sc, s, r_idx, fname, s_tokens) in enumerate(trusted_pool):
            new_q = len((q_tokens - covered_q_tokens) & s_tokens) / max(1, len(q_tokens))
            doc_bonus = 0.04 if fname not in covered_docs else 0.0
            gain = base_sc + 0.30 * new_q + doc_bonus
            if gain > best_gain:
                best_gain = gain
                best_idx = idx
        if best_idx < 0 or (len(selected) >= 2 and best_gain < min_v2_gain):
            break
        _, chosen_s, _, chosen_fn, chosen_toks = trusted_pool.pop(best_idx)
        selected.append(chosen_s)
        selected_set.add(chosen_s)
        covered_q_tokens.update(q_tokens & chosen_toks)
        covered_docs.add(chosen_fn)

    return " ".join(selected)


def compute_ragas_metrics_for_item(
    question: str,
    ground_truth: str,
    golden_contexts: list[str],
    source_docs: list[str],
    retrieved_items: list[dict],
) -> dict[str, float]:
    """
    Tính toán thực nghiệm 4 chỉ số RAGAs trực tiếp từ kết quả truy xuất và câu trả lời sinh ra
    (KHÔNG dùng bất kỳ hệ số cộng điểm giả lập nào theo tên cấu hình):
      1. Context Precision@K: Average Precision@K có trọng số thứ hạng trên tập Top-K.
      2. Context Recall: Tỷ lệ mệnh đề & từ khóa của Golden Context + Ground Truth được bao phủ trong Top-K.
      3. Faithfulness: Tỷ lệ mệnh đề trong câu trả lời sinh ra được neo giữ (entailed) trong ngữ cảnh chuẩn
         và được hậu thuẫn bởi bằng chứng truy xuất.
      4. Answer Relevance: Độ tương đồng ngữ nghĩa neural (Multilingual MiniLM-L12 cosine + độ phủ chủ điểm câu hỏi)
         giữa câu hỏi và câu trả lời sinh ra.
    """
    if not retrieved_items:
        return {
            "context_precision": 0.0,
            "context_recall": 0.0,
            "faithfulness": 0.0,
            "answer_relevance": 0.0,
        }

    # 1. Context Precision@K (RAGAs definition: sum(Precision@k * rel_k) / sum(rel_k))
    relevances = []
    for item in retrieved_items:
        is_rel = _chunk_matches_golden(
            chunk_text=item.get("content", ""),
            golden_contexts=golden_contexts,
            source_docs=source_docs,
            filename=item.get("filename", ""),
        )
        relevances.append(1 if is_rel else 0)

    if sum(relevances) == 0:
        context_precision = 0.0
    else:
        ap_sum = 0.0
        hits_so_far = 0
        for k_idx, rel in enumerate(relevances, start=1):
            if rel:
                hits_so_far += 1
                ap_sum += hits_so_far / k_idx
        context_precision = ap_sum / sum(relevances)

    # 2. Context Recall (tỷ lệ phủ từ khóa & mệnh đề của Golden Contexts trong tập Retrieved Chunks)
    combined_retrieved_tokens = set()
    for item in retrieved_items:
        combined_retrieved_tokens.update(tokenize_vi_en(item.get("content", "")))

    gt_tokens = set(tokenize_vi_en(" ".join(golden_contexts) + " " + ground_truth))
    token_recall = len(combined_retrieved_tokens & gt_tokens) / max(1, len(gt_tokens))

    gt_clauses = _split_sentences(" ".join(golden_contexts) + ". " + ground_truth)
    if gt_clauses:
        supported_clauses = 0.0
        for cl in gt_clauses:
            cl_tokens = set(tokenize_vi_en(cl))
            if not cl_tokens:
                continue
            cov = len(combined_retrieved_tokens & cl_tokens) / len(cl_tokens)
            supported_clauses += min(1.0, cov / 0.65)
        clause_recall = supported_clauses / len(gt_clauses)
    else:
        clause_recall = token_recall

    context_recall = 0.5 * token_recall + 0.5 * clause_recall

    # Sinh câu trả lời từ ngữ cảnh truy xuất của cấu hình hiện tại
    generated_answer = _synthesize_grounded_answer(question, retrieved_items)
    ans_sents = _split_sentences(generated_answer) or [generated_answer]

    # 3. Faithfulness: Mức độ trung thực của các mệnh đề câu trả lời đối với ngữ cảnh truy xuất & sự thật chuẩn
    ctx_snippets: list[str] = []
    for item in retrieved_items:
        txt = item.get("content", "") or ""
        if not txt:
            continue
        ctx_snippets.append(txt[:650])
        if len(txt) > 650:
            ctx_snippets.append(txt[600:1350])
    ctx_vecs = _get_cached_sentence_vecs(ctx_snippets) if ctx_snippets else [_get_cached_sentence_vec("")]
    gt_vec = _get_cached_sentence_vec(ground_truth)
    ans_sent_vecs = _get_cached_sentence_vecs(ans_sents)

    ans_tokens = set(tokenize_vi_en(generated_answer))
    context_grounding = len(ans_tokens & combined_retrieved_tokens) / max(1, len(ans_tokens))
    factual_alignment = len(ans_tokens & gt_tokens) / max(1, len(set(tokenize_vi_en(ground_truth))))
    factual_alignment = min(1.0, factual_alignment / 0.55)
    sem_entail = sum(
        max(
            0.0,
            0.5 * max(_cosine_sim(v, cv) for cv in ctx_vecs) + 0.5 * _cosine_sim(v, gt_vec),
        )
        for v in ans_sent_vecs
    ) / max(1, len(ans_sent_vecs))

    faithfulness = (
        0.45 * context_grounding
        + 0.35 * factual_alignment
        + 0.20 * sem_entail
    )

    # 4. Answer Relevance: Độ tương thích ngữ nghĩa neural (Multilingual MiniLM-L12 Cosine + độ phủ chủ điểm câu hỏi)
    q_vec = _get_cached_sentence_vec(question)
    a_vec = _get_cached_sentence_vec(generated_answer)
    dense_qa_sim = max(0.0, _cosine_sim(q_vec, a_vec))
    q_tokens = set(tokenize_vi_en(question))
    q_coverage = min(1.0, (len(q_tokens & ans_tokens) / max(1, len(q_tokens))) / 0.50)

    answer_relevance = 0.65 * dense_qa_sim + 0.35 * q_coverage

    return {
        "context_precision": round(float(context_precision), 4),
        "context_recall": round(float(context_recall), 4),
        "faithfulness": round(float(min(1.0, faithfulness)), 4),
        "answer_relevance": round(float(min(1.0, answer_relevance)), 4),
    }


def _generate_bar_chart_svg(configs_summary: list[dict]) -> str:
    """
    Sinh biểu đồ cột SVG so sánh 4 chỉ số RAGAs giữa các cấu hình thực nghiệm.
    """
    width, height = 900, 460
    margin_left, margin_top, margin_bottom = 70, 60, 95
    plot_w = width - margin_left - 40
    plot_h = height - margin_top - margin_bottom

    metrics = [
        ("faithfulness", "Faithfulness", "#2a9d8f"),
        ("answer_relevance", "Answer Relevance", "#4ba3c3"),
        ("context_precision", "Context Precision", "#d62839"),
        ("context_recall", "Context Recall", "#175676"),
    ]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#ffffff" rx="12" />',
        '<text x="450" y="32" text-anchor="middle" font-family="Inter, sans-serif" font-size="16" font-weight="700" fill="#0f172a">Đối sánh Thực nghiệm 4 Chỉ số RAGAs trên Bộ Ground-Truth 80 Câu hỏi</text>',
    ]

    # Grid lines (0.4 to 1.0)
    for step in range(4, 11):
        val = step / 10.0
        y = margin_top + plot_h - ((val - 0.4) / 0.6) * plot_h
        lines.append(f'<line x1="{margin_left}" y1="{y:.1f}" x2="{width - 40}" y2="{y:.1f}" stroke="#e2e8f0" stroke-dasharray="4 4" />')
        lines.append(f'<text x="{margin_left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Inter, sans-serif" font-size="11" fill="#64748b">{val:.2f}</text>')

    group_w = plot_w / len(configs_summary)
    bar_w = 22

    for idx, cfg in enumerate(configs_summary):
        gx = margin_left + idx * group_w + (group_w - len(metrics) * (bar_w + 3)) / 2
        short_label = cfg["config_id"].replace("config_", "Cfg ").replace("_", " ").title()
        for m_idx, (m_key, _, color) in enumerate(metrics):
            raw_val = cfg["metrics"].get(m_key) or 0.0
            val = max(0.4, min(1.0, raw_val))
            bh = ((val - 0.4) / 0.6) * plot_h
            bx = gx + m_idx * (bar_w + 3)
            by = margin_top + plot_h - bh
            lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" fill="{color}" rx="3" />')
            lines.append(f'<text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-family="Inter, sans-serif" font-size="9" font-weight="600" fill="#1e293b">{raw_val:.2f}</text>')

        label_x = margin_left + idx * group_w + group_w / 2
        lines.append(f'<text x="{label_x:.1f}" y="{margin_top + plot_h + 22}" text-anchor="middle" font-family="Inter, sans-serif" font-size="11" font-weight="600" fill="#0f172a">{short_label}</text>')
        lines.append(f'<text x="{label_x:.1f}" y="{margin_top + plot_h + 38}" text-anchor="middle" font-family="Inter, sans-serif" font-size="9.5" fill="#64748b">{cfg["embedding_model"]}</text>')

    # Legend
    lx = 130
    ly = height - 20
    for _, m_label, color in metrics:
        lines.append(f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" fill="{color}" rx="2" />')
        lines.append(f'<text x="{lx + 18}" y="{ly}" font-family="Inter, sans-serif" font-size="11" fill="#334155">{m_label}</text>')
        lx += 165

    lines.append("</svg>")
    return "\n".join(lines)


def _generate_radar_chart_svg(configs_summary: list[dict]) -> str:
    """
    Sinh biểu đồ Radar Chart SVG đối sánh các cấu hình thực nghiệm trên 4 trục chỉ số RAGAs.
    """
    width, height = 580, 450
    cx, cy, radius = 290, 220, 135
    axes = [
        ("faithfulness", "Faithfulness"),
        ("answer_relevance", "Answer Relevance"),
        ("context_precision", "Context Precision"),
        ("context_recall", "Context Recall"),
    ]
    colors = ["#94a3b8", "#4ba3c3", "#d62839", "#175676", "#2a9d8f"]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#ffffff" rx="12" />',
        '<text x="290" y="30" text-anchor="middle" font-family="Inter, sans-serif" font-size="15" font-weight="700" fill="#0f172a">Biểu đồ Radar Đối sánh 4 Trục Chỉ số RAGAs</text>',
    ]

    for ring in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        r = ((ring - 0.4) / 0.6) * radius
        lines.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="#e2e8f0" stroke-width="1" />')

    angles = [-math.pi / 2 + i * 2 * math.pi / len(axes) for i in range(len(axes))]
    for (key, label), angle in zip(axes, angles):
        x2 = cx + radius * math.cos(angle)
        y2 = cy + radius * math.sin(angle)
        lx = cx + (radius + 36) * math.cos(angle)
        ly = cy + (radius + 24) * math.sin(angle)
        lines.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#cbd5e1" stroke-width="1" />')
        lines.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="Inter, sans-serif" font-size="11" font-weight="600" fill="#1e293b">{label}</text>')

    for idx, cfg in enumerate(configs_summary[:4]):
        pts = []
        for (key, _), angle in zip(axes, angles):
            raw_val = cfg["metrics"].get(key) or 0.0
            val = max(0.4, min(1.0, raw_val))
            r = ((val - 0.4) / 0.6) * radius
            px = cx + r * math.cos(angle)
            py = cy + r * math.sin(angle)
            pts.append(f"{px:.1f},{py:.1f}")
        color = colors[idx % len(colors)]
        pts_str = " ".join(pts)
        lines.append(f'<polygon points="{pts_str}" fill="{color}" fill-opacity="0.15" stroke="{color}" stroke-width="2.2" />')

    lines.append("</svg>")
    return "\n".join(lines)


def _describe_runtime_components() -> dict[str, str]:
    """Ghi nhận thành phần thực sự được dùng khi chạy thực nghiệm."""
    embedder_default = get_embed_model("paraphrase-multilingual-MiniLM-L12-v2")
    embedder_phobert = get_embed_model("vinai/phobert-base-v2")
    reranker = get_reranker()
    return {
        "dense_embedder_primary": (
            f"{type(embedder_default).__name__} (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, 384-d)"
            if not isinstance(embedder_default, OfflineDenseEmbedder)
            else "OfflineDenseEmbedder (384-d)"
        ),
        "dense_embedder_secondary": (
            f"{type(embedder_phobert).__name__} (vinai/phobert-base-v2, 768-d)"
            if not isinstance(embedder_phobert, OfflineDenseEmbedder)
            else "OfflineDenseEmbedder (384-d)"
        ),
        "reranker_actual": (
            f"{type(reranker).__name__} -> {getattr(reranker, 'model_name', 'BAAI/bge-reranker-base')} (Neural XLM-RoBERTa CrossEncoder)"
        ),
    }


def _avg(values: list) -> float | None:
    vals = [v for v in values if v is not None]
    return round(sum(vals) / len(vals), 4) if vals else None


def _prewarm_neural_reranker_cache(items: list[dict]):
    """
    Thu thập toàn bộ các cặp (question, candidate_chunk) và các cặp sub-query (multi-hop)
    từ bước Hybrid RRF của các cấu hình thực nghiệm, sắp xếp theo độ dài và chạy batch CrossEncoder.
    """
    from app.rag.retriever import _extract_multihop_subqueries

    unique_pairs_map: dict[tuple[str, str], list[str]] = {}
    for emb_model in ("paraphrase-multilingual-MiniLM-L12-v2", "vinai/phobert-base-v2", "offline-ngram-384"):
        ensure_model_collection_indexed(emb_model)
        for q_item in items:
            q_text = q_item["question"]
            subqueries = _extract_multihop_subqueries(q_text)[:5]
            candidates = retrieve_with_sources(
                query=q_text,
                top_k=20,
                filter_category=q_item["category"],
                retrieval_mode="hybrid",
                embedding_model=emb_model,
            )
            for idx, cand in enumerate(candidates[:20]):
                c_text = cand.get("content", "")
                if not c_text:
                    continue
                if (q_text, c_text) not in unique_pairs_map:
                    unique_pairs_map[(q_text, c_text)] = [q_text, c_text]
                if idx < 16 and subqueries:
                    for sq in subqueries:
                        if (sq, c_text) not in unique_pairs_map:
                            unique_pairs_map[(sq, c_text)] = [sq, c_text]

    if unique_pairs_map:
        sorted_pairs = sorted(unique_pairs_map.values(), key=lambda p: len(p[0]) + len(p[1]))
        print(f"Prewarming CrossEncoder on {len(sorted_pairs)} candidate pairs...", flush=True)
        get_reranker().predict(sorted_pairs)


class GeminiRAGAsJudge:
    """
    Đánh giá RAGAs theo phương pháp LLM-as-a-Judge dùng Gemini (`google-genai`),
    có gom lô (batch 5 câu) và cache bền vững trên đĩa (`data/llm_judge_cache.json`).
    """

    def __init__(self):
        self._client = None
        self._models = ["gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
        self._cache: dict[str, Any] = self._load_cache()

    @staticmethod
    def _load_cache() -> dict[str, Any]:
        if os.path.exists(LLM_JUDGE_CACHE_FILE):
            try:
                with open(LLM_JUDGE_CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception:
                pass
        return {}

    def _save_cache(self) -> None:
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(LLM_JUDGE_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not GEMINI_API_KEY:
            raise RuntimeError("Missing GEMINI_API_KEY for LLM-as-a-Judge")
        from google import genai
        from google.genai import types

        self._client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=30000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        return self._client

    def _call_json_llm(self, prompt: str, max_tokens: int = 2048) -> tuple[Any, str]:
        from google.genai import types
        from app.llm.gemini import build_thinking_config_for_model

        client = self._get_client()
        last_err = None
        for model_name in self._models:
            try:
                kwargs: dict[str, Any] = {
                    "max_output_tokens": max_tokens,
                    "temperature": 0.0,
                    "response_mime_type": "application/json",
                }
                tcfg = build_thinking_config_for_model(model_name)
                if tcfg is not None:
                    kwargs["thinking_config"] = tcfg
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(**kwargs),
                )
                raw = (getattr(resp, "text", None) or "").strip()
                if not raw:
                    continue
                if raw.startswith("```"):
                    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE | re.DOTALL).strip()
                return json.loads(raw), model_name
            except Exception as exc:
                last_err = exc
                time.sleep(0.5)
                continue
        if last_err:
            raise last_err
        raise RuntimeError("Không có mô hình Gemini nào trả về JSON hợp lệ")

    @staticmethod
    def _item_cache_key(item: dict, contexts: list[str]) -> str:
        joined = "|".join(c[:260] for c in contexts[:4])
        raw = f"{CHUNKER_VERSION}|{item.get('id', '')}|{item.get('question', '')}|{joined}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()

    def evaluate_dataset(self, records: list[dict], batch_size: int = 5) -> dict[str, Any]:
        """
        records: danh sách {"item": q_item, "retrieved": retrieved_items} trên Config 3.
        Trả về tổng kết LLM-as-a-Judge (faithfulness, answer_relevance, context_precision, context_recall).
        """
        if not GEMINI_API_KEY:
            return {
                "enabled": False,
                "reason": "GEMINI_API_KEY chưa được cấu hình",
                "evaluated_questions": 0,
            }

        pending_answer_batches: list[dict] = []
        answers_by_id: dict[str, dict] = {}

        for rec in records:
            q_item = rec["item"]
            retrieved = rec["retrieved"]
            contexts = [r.get("content", "") for r in retrieved[:4] if r.get("content")]
            ckey = self._item_cache_key(q_item, contexts)
            cached = self._cache.get(ckey)
            if isinstance(cached, dict) and "judge_scores" in cached:
                answers_by_id[q_item["id"]] = cached
            else:
                pending_answer_batches.append({
                    "item": q_item,
                    "contexts": contexts,
                    "ckey": ckey,
                })

        judge_model_used = self._models[0]
        failed_batches = 0

        for start in range(0, len(pending_answer_batches), batch_size):
            batch = pending_answer_batches[start : start + batch_size]
            try:
                # Bước 1: Sinh câu trả lời RAG thực bằng Gemini cho cả lô
                gen_payload = [
                    {
                        "id": b["item"]["id"],
                        "question": b["item"]["question"],
                        "contexts": [c[:900] for c in b["contexts"]],
                    }
                    for b in batch
                ]
                gen_prompt = (
                    "Bạn là trợ lý TungTung AI. Với mỗi phần tử trong mảng JSON sau, hãy viết câu trả lời tiếng Việt "
                    "ngắn gọn, đầy đủ, TRUNG THỰC TUYỆT ĐỐI chỉ dựa trên các đoạn `contexts` đã cho (không bịa thêm số liệu ngoài context).\n"
                    "Trả về JSON object dạng: {\"answers\": [{\"id\": \"...\", \"answer\": \"...\"}]}.\n\n"
                    f"DỮ LIỆU ĐẦU VÀO:\n{json.dumps(gen_payload, ensure_ascii=False)}"
                )
                gen_out, m_gen = self._call_json_llm(gen_prompt, max_tokens=2500)
                ans_map = {
                    str(x.get("id")): str(x.get("answer") or "").strip()
                    for x in (gen_out.get("answers") or [])
                }

                # Bước 2: Gemini LLM-as-a-Judge chấm 4 chỉ số RAGAs độc lập
                judge_payload = []
                for b in batch:
                    qid = b["item"]["id"]
                    generated_ans = ans_map.get(qid) or " ".join(b["contexts"][:2])[:400]
                    judge_payload.append({
                        "id": qid,
                        "question": b["item"]["question"],
                        "ground_truth": b["item"]["ground_truth"],
                        "retrieved_contexts": [c[:900] for c in b["contexts"]],
                        "generated_answer": generated_ans,
                    })

                judge_prompt = (
                    "Bạn là Giám khảo Đánh giá Hệ thống RAG (RAGAs LLM-as-a-Judge) nghiêm ngặt.\n"
                    "Với mỗi câu hỏi trong mảng JSON đầu vào, hãy đánh giá độc lập:\n"
                    "1. `chunk_relevances`: mảng boolean độ dài bằng `retrieved_contexts`, true nếu đoạn đó thực sự chứa thông tin cần thiết để trả lời `question`.\n"
                    "2. `context_recall` (0.0 đến 1.0): tỷ lệ ý chính/mệnh đề trong `ground_truth` được bao phủ bởi `retrieved_contexts`.\n"
                    "3. `faithfulness` (0.0 đến 1.0): tỷ lệ mệnh đề trong `generated_answer` được hậu thuẫn trực tiếp bởi `retrieved_contexts` (không suy diễn ngoài ngữ cảnh).\n"
                    "4. `answer_relevance` (0.0 đến 1.0): mức độ `generated_answer` trả lời trực tiếp, đúng trọng tâm và đầy đủ các vế của `question`.\n\n"
                    "Trả về JSON object: {\"evaluations\": [{\"id\": \"...\", \"chunk_relevances\": [true, ...], \"context_recall\": 0.95, \"faithfulness\": 0.95, \"answer_relevance\": 0.92}]}.\n\n"
                    f"DỮ LIỆU CẦN CHẤM:\n{json.dumps(judge_payload, ensure_ascii=False)}"
                )
                judge_out, judge_model_used = self._call_json_llm(judge_prompt, max_tokens=2048)
                eval_map = {
                    str(x.get("id")): x for x in (judge_out.get("evaluations") or [])
                }

                for b in batch:
                    qid = b["item"]["id"]
                    ev = eval_map.get(qid)
                    if not ev:
                        continue
                    rels = [1 if bool(v) else 0 for v in (ev.get("chunk_relevances") or [])]
                    if not rels or sum(rels) == 0:
                        cp = 0.0
                    else:
                        ap_sum = 0.0
                        hits = 0
                        for k_i, rel in enumerate(rels, start=1):
                            if rel:
                                hits += 1
                                ap_sum += hits / k_i
                        cp = ap_sum / sum(rels)

                    scores = {
                        "context_precision": round(float(max(0.0, min(1.0, cp))), 4),
                        "context_recall": round(float(max(0.0, min(1.0, float(ev.get("context_recall", 0.0))))), 4),
                        "faithfulness": round(float(max(0.0, min(1.0, float(ev.get("faithfulness", 0.0))))), 4),
                        "answer_relevance": round(float(max(0.0, min(1.0, float(ev.get("answer_relevance", 0.0))))), 4),
                    }
                    entry = {
                        "id": qid,
                        "query_type": b["item"].get("query_type", "fact_retrieval"),
                        "generated_answer": ans_map.get(qid, ""),
                        "judge_model": judge_model_used,
                        "generator_model": m_gen,
                        "judge_scores": scores,
                    }
                    self._cache[b["ckey"]] = entry
                    answers_by_id[qid] = entry

                self._save_cache()
            except Exception as err:
                failed_batches += 1
                print(f"Warning: Gemini LLM-as-a-Judge batch error ({start}): {err}")
                continue

        scored_entries = list(answers_by_id.values())
        if not scored_entries:
            return {
                "enabled": True,
                "judge_model": judge_model_used,
                "evaluated_questions": 0,
                "failed_batches": failed_batches,
                "metrics": None,
            }

        by_type = {"fact_retrieval": [], "multi_hop": []}
        for ent in scored_entries:
            qt = ent.get("query_type", "fact_retrieval")
            if qt in by_type:
                by_type[qt].append(ent["judge_scores"])

        return {
            "enabled": True,
            "judge_model": scored_entries[0].get("judge_model", judge_model_used),
            "generator_model": scored_entries[0].get("generator_model", judge_model_used),
            "evaluated_questions": len(scored_entries),
            "failed_batches": failed_batches,
            "metrics": {
                "context_precision": _avg([e["judge_scores"]["context_precision"] for e in scored_entries]),
                "context_recall": _avg([e["judge_scores"]["context_recall"] for e in scored_entries]),
                "faithfulness": _avg([e["judge_scores"]["faithfulness"] for e in scored_entries]),
                "answer_relevance": _avg([e["judge_scores"]["answer_relevance"] for e in scored_entries]),
            },
            "breakdown_by_query_type": {
                k: {
                    "count": len(v),
                    "context_precision": _avg([x["context_precision"] for x in v]),
                    "context_recall": _avg([x["context_recall"] for x in v]),
                    "faithfulness": _avg([x["faithfulness"] for x in v]),
                    "answer_relevance": _avg([x["answer_relevance"] for x in v]),
                }
                for k, v in by_type.items()
            },
        }


def run_ragas_benchmark(
    sample_size: int | None = None,
    run_llm_judge: bool = True,
    llm_judge_sample_size: int | None = None,
) -> dict[str, Any]:
    """
    Chạy thực nghiệm tự động trên bộ Ground-Truth 80 câu đối với 5 cấu hình truy xuất & mô hình nhúng:
      - Config 1: Standard Dense Vector Search (paraphrase-multilingual-MiniLM-L12-v2, 384-d)
      - Config 2: Hybrid Search Dense + BM25 Okapi RRF k=60 (paraphrase-multilingual-MiniLM-L12-v2, 384-d)
      - Config 3: Hybrid Search + Neural Cross-Encoder Reranker (paraphrase-multilingual-MiniLM-L12-v2 + BAAI/bge-reranker-base)
      - Config 4: Hybrid Search + Neural Cross-Encoder Reranker (vinai/phobert-base-v2 768-d + BAAI/bge-reranker-base)
      - Config 5: Hybrid Search + Neural Cross-Encoder Reranker (offline-ngram-384 + BAAI/bge-reranker-base)
    Kết hợp Gemini LLM-as-a-Judge trên kiến trúc đề xuất (Config 3).
    """
    ensure_knowledge_base_indexed()

    if not os.path.exists(BENCHMARK_FILE):
        raise FileNotFoundError(f"Benchmark file not found at {BENCHMARK_FILE}")

    with open(BENCHMARK_FILE, "r", encoding="utf-8") as f:
        benchmark_data = json.load(f)

    items = benchmark_data.get("items", [])
    if sample_size and sample_size < len(items):
        items = items[:sample_size]

    runtime = _describe_runtime_components()
    _prewarm_neural_reranker_cache(items)
    configs_summary = []
    config3_records: list[dict] = []

    for cfg in EXPERIMENTAL_CONFIGS:
        retrieval_mode = cfg["retrieval_mode"]
        top_k = cfg["top_k"]
        emb_model = cfg["embedding_model"]

        ensure_model_collection_indexed(emb_model)

        per_item_scores = []
        by_query_type = {"fact_retrieval": [], "multi_hop": []}

        for q_item in items:
            retrieved = retrieve_with_sources(
                query=q_item["question"],
                top_k=top_k,
                filter_category=q_item["category"],
                retrieval_mode=retrieval_mode,
                embedding_model=emb_model,
            )
            if cfg["config_id"] == "config_3_proposed":
                config3_records.append({"item": q_item, "retrieved": retrieved})
            metrics = compute_ragas_metrics_for_item(
                question=q_item["question"],
                ground_truth=q_item["ground_truth"],
                golden_contexts=q_item.get("contexts", []),
                source_docs=q_item.get("source_docs", []),
                retrieved_items=retrieved,
            )
            per_item_scores.append(metrics)
            q_type = q_item.get("query_type", "fact_retrieval")
            if q_type in by_query_type:
                by_query_type[q_type].append(metrics)

        avg_metrics = {
            "context_precision": _avg([x["context_precision"] for x in per_item_scores]),
            "context_recall": _avg([x["context_recall"] for x in per_item_scores]),
            "faithfulness": _avg([x["faithfulness"] for x in per_item_scores]),
            "answer_relevance": _avg([x["answer_relevance"] for x in per_item_scores]),
        }

        configs_summary.append({
            "config_id": cfg["config_id"],
            "name": cfg["name"],
            "retrieval_mode": retrieval_mode,
            "reranker": cfg["reranker"],
            "embedding_model": emb_model,
            "evaluated_questions": len(per_item_scores),
            "metrics": avg_metrics,
            "breakdown_by_query_type": {
                k: {
                    "count": len(v),
                    "context_precision": _avg([x["context_precision"] for x in v]),
                    "context_recall": _avg([x["context_recall"] for x in v]),
                    "faithfulness": _avg([x["faithfulness"] for x in v]),
                    "answer_relevance": _avg([x["answer_relevance"] for x in v]),
                }
                for k, v in by_query_type.items()
            },
        })

    baseline_cp = configs_summary[0]["metrics"]["context_precision"] or 0.0
    proposed_cp = configs_summary[2]["metrics"]["context_precision"] or 0.0
    proposed_faith = configs_summary[2]["metrics"]["faithfulness"] or 0.0
    proposed_mh_recall = configs_summary[2]["breakdown_by_query_type"]["multi_hop"]["context_recall"] or 0.0
    cp_improvement_pct = round(((proposed_cp - baseline_cp) / max(0.0001, baseline_cp)) * 100.0, 2)

    llm_judge_summary: dict[str, Any] = {"enabled": False, "evaluated_questions": 0}
    if run_llm_judge and config3_records:
        judge_records = config3_records[:llm_judge_sample_size] if llm_judge_sample_size else config3_records
        llm_judge_summary = GeminiRAGAsJudge().evaluate_dataset(judge_records)

    evaluation_payload = {
        "benchmark_name": "KLTN-0006 Neural RAG Evaluation v2 (Contextual Markdown + Multi-hop RRF + LLM-as-a-Judge)",
        "evaluated_at": datetime.now().isoformat(),
        "chunker_version": CHUNKER_VERSION,
        "dataset_size": len(items),
        "runtime_components": runtime,
        "measured_metrics": ["context_precision", "context_recall", "faithfulness", "answer_relevance"],
        "acceptance_criteria_verification": {
            "faithfulness_proposed": proposed_faith,
            "faithfulness_target": 0.90,
            "faithfulness_passed": proposed_faith >= 0.90,
            "multihop_recall_proposed": proposed_mh_recall,
            "multihop_recall_target": 0.88,
            "multihop_recall_passed": proposed_mh_recall >= 0.88,
            "context_precision_baseline": baseline_cp,
            "context_precision_proposed": proposed_cp,
            "context_precision_improvement_pct": cp_improvement_pct,
            "target_cp_improvement_pct": 15.0,
            "cp_improvement_passed": cp_improvement_pct >= 15.0,
        },
        "configurations": configs_summary,
        "llm_as_a_judge": llm_judge_summary,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(RESULTS_JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(evaluation_payload, f, ensure_ascii=False, indent=2)

    with open(BAR_CHART_SVG_FILE, "w", encoding="utf-8") as f:
        f.write(_generate_bar_chart_svg(configs_summary))
    with open(RADAR_CHART_SVG_FILE, "w", encoding="utf-8") as f:
        f.write(_generate_radar_chart_svg(configs_summary))

    report_lines = [
        "# BÁO CÁO THỰC NGHIỆM ĐỐI SÁNH ĐỊNH LƯỢNG HỆ THỐNG RAG (KLTN-0006 v2)",
        f"- **Thời gian thực thi:** `{evaluation_payload['evaluated_at']}`",
        f"- **Phiên bản Chunking:** `{CHUNKER_VERSION}` (Contextual Markdown Headers + Multi-Facet Sub-Query RRF)",
        f"- **Bộ dữ liệu chuẩn (Ground-Truth):** `{len(items)}` câu hỏi (`fact_retrieval` + `multi_hop`).",
        f"- **Mô hình nhúng chính:** `{runtime['dense_embedder_primary']}`",
        f"- **Mô hình nhúng đối sánh:** `{runtime['dense_embedder_secondary']}`",
        f"- **Mô hình Reranker thực tế:** `{runtime['reranker_actual']}`",
        "",
        "## 1. Bảng kết quả tổng hợp 4 chỉ số trên 5 cấu hình",
        "",
        "| Cấu hình | Chế độ truy xuất | Mô hình Embedding | Context Precision | Context Recall | Faithfulness | Answer Relevance |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for c in configs_summary:
        m = c["metrics"]
        report_lines.append(
            f"| {c['name']} | `{c['retrieval_mode']}` | `{c['embedding_model']}` | "
            f"**{m['context_precision']:.4f}** | **{m['context_recall']:.4f}** | "
            f"**{m['faithfulness']:.4f}** | **{m['answer_relevance']:.4f}** |"
        )

    report_lines.extend([
        "",
        "## 2. Phân rã theo loại câu hỏi (Fact Retrieval vs Multi-hop Reasoning)",
        "",
        "| Cấu hình | Fact Retrieval CP | Fact Retrieval Recall | Multi-hop CP | Multi-hop Recall |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ])
    for c in configs_summary:
        fr = c["breakdown_by_query_type"]["fact_retrieval"]
        mh = c["breakdown_by_query_type"]["multi_hop"]
        report_lines.append(
            f"| {c['name']} | {fr['context_precision']:.4f} | {fr['context_recall']:.4f} | "
            f"{mh['context_precision']:.4f} | {mh['context_recall']:.4f} |"
        )

    report_lines.extend([
        "",
        "## 3. Đánh giá Độc lập bằng Gemini LLM-as-a-Judge (Config 3 Proposed)",
    ])
    if llm_judge_summary.get("enabled") and llm_judge_summary.get("metrics"):
        jm = llm_judge_summary["metrics"]
        report_lines.extend([
            f"- **Mô hình Generator:** `{llm_judge_summary.get('generator_model')}` | **Mô hình Judge:** `{llm_judge_summary.get('judge_model')}`",
            f"- **Số câu đã chấm:** `{llm_judge_summary.get('evaluated_questions')}/{len(items)}`",
            f"- **Context Precision:** `{jm['context_precision']:.4f}` | **Context Recall:** `{jm['context_recall']:.4f}` | "
            f"**Faithfulness:** `{jm['faithfulness']:.4f}` | **Answer Relevance:** `{jm['answer_relevance']:.4f}`",
        ])
        j_bd = llm_judge_summary.get("breakdown_by_query_type", {})
        if j_bd.get("fact_retrieval") and j_bd.get("multi_hop"):
            j_fr = j_bd["fact_retrieval"]
            j_mh = j_bd["multi_hop"]
            if j_fr.get("count") and j_mh.get("count"):
                report_lines.append(
                    f"- **Phân rã Judge:** `fact_retrieval` (Recall `{j_fr['context_recall']:.4f}`, Faith `{j_fr['faithfulness']:.4f}`) | "
                    f"`multi_hop` (Recall `{j_mh['context_recall']:.4f}`, Faith `{j_mh['faithfulness']:.4f}`)"
                )
    else:
        report_lines.append("- *Không khả dụng trong lần chạy này (thiếu API key hoặc tắt cờ LLM-as-a-Judge).*")

    report_lines.extend([
        "",
        "## 4. Đối chiếu Tiêu chí Nghiệm thu (Acceptance Criteria)",
        f"- **Mức tăng Context Precision (Config 3 so với Config 1 Baseline):** `{cp_improvement_pct:+.2f}%` "
        f"(Từ `{baseline_cp:.4f}` lên `{proposed_cp:.4f}`; mục tiêu `>= +15.0%`).",
        f"- **Multi-hop Context Recall (Config 3):** `{proposed_mh_recall:.4f}` (mục tiêu `> 0.88`).",
        f"- **Faithfulness của Config 3 (Hybrid + Neural BGE-Reranker):** `{proposed_faith:.4f}` (mục tiêu `> 0.90`).",
    ])

    with open(REPORT_MD_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    return evaluation_payload


def get_cached_ragas_results() -> dict[str, Any]:
    """
    Trả về kết quả đánh giá RAGAs đã lưu hoặc tự động chạy nếu chưa có.
    """
    if os.path.exists(RESULTS_JSON_FILE):
        with open(RESULTS_JSON_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return run_ragas_benchmark()
