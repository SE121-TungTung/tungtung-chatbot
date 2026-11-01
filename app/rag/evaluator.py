import os
import re
import json
import math
from datetime import datetime
from typing import Any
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

EXPERIMENTAL_CONFIGS = [
    {
        "config_id": "config_1_baseline",
        "name": "Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12)",
        "retrieval_mode": "standard",
        "reranker": "None",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 4,
    },
    {
        "config_id": "config_2_hybrid",
        "name": "Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12)",
        "retrieval_mode": "hybrid",
        "reranker": "None",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 4,
    },
    {
        "config_id": "config_3_proposed",
        "name": "Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
        "top_k": 4,
    },
    {
        "config_id": "config_4_phobert",
        "name": "Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "vinai/phobert-base-v2",
        "top_k": 4,
    },
    {
        "config_id": "config_5_lexical_proj",
        "name": "Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d)",
        "retrieval_mode": "hybrid_rerank",
        "reranker": "BAAI/bge-reranker-base",
        "embedding_model": "offline-ngram-384",
        "top_k": 4,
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
    raw = re.split(r"(?<=[.!?;\n])\s+", (text or "").strip())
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


def _synthesize_grounded_answer(question: str, retrieved_items: list[dict]) -> str:
    """
    Tổng hợp câu trả lời trích xuất-kiến tạo (extractive-generative synthesis) trực tiếp từ
    tập ngữ cảnh retrieved_items bằng vector ngữ nghĩa neural (Multilingual MiniLM-L12) và độ phủ từ khóa,
    ưu tiên các câu từ các chunk xếp hạng cao nhất.
    """
    if not retrieved_items:
        return "Hệ thống chưa tìm thấy quy định cụ thể về vấn đề này trong tài liệu hiện tại."

    candidate_sents = []
    seen = set()
    for rank_idx, item in enumerate(retrieved_items[:4]):
        content = item.get("content", "")
        fname = item.get("filename", "")
        for s in _split_sentences(content):
            norm_s = s.lower()
            if norm_s not in seen:
                seen.add(norm_s)
                candidate_sents.append((s, rank_idx, fname))

    if not candidate_sents:
        return retrieved_items[0].get("content", "")[:400]

    q_vec = _get_cached_sentence_vec(question)
    sent_texts = [s for s, _, _ in candidate_sents]
    sent_vecs = _get_cached_sentence_vecs(sent_texts)

    q_tokens = set(tokenize_vi_en(question))
    scored = []
    for (s, rank_idx, fname), s_vec in zip(candidate_sents, sent_vecs):
        s_tokens = set(tokenize_vi_en(s))
        lex_overlap = len(q_tokens & s_tokens) / max(1, len(q_tokens))
        sem_sim = max(0.0, _cosine_sim(q_vec, s_vec))
        # Trọng số vị trí thứ hạng của chunk được truy xuất (rank 0 cao nhất)
        rank_weight = 1.0 / (1.0 + 0.20 * rank_idx)
        combined = (sem_sim * 0.60 + lex_overlap * 0.40) * rank_weight
        scored.append((combined, s, fname))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [s for _, s, _ in scored[:4]]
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
    top_context_text = " ".join(item.get("content", "") for item in retrieved_items[:4])
    ctx_vec = _get_cached_sentence_vec(top_context_text[:900])
    gt_vec = _get_cached_sentence_vec(ground_truth)
    ans_sent_vecs = _get_cached_sentence_vecs(ans_sents)

    ans_tokens = set(tokenize_vi_en(generated_answer))
    context_grounding = len(ans_tokens & combined_retrieved_tokens) / max(1, len(ans_tokens))
    factual_alignment = len(ans_tokens & gt_tokens) / max(1, len(set(tokenize_vi_en(ground_truth))))
    factual_alignment = min(1.0, factual_alignment / 0.55)
    sem_entail = sum(max(0.0, 0.5 * _cosine_sim(v, ctx_vec) + 0.5 * _cosine_sim(v, gt_vec)) for v in ans_sent_vecs) / max(1, len(ans_sent_vecs))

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
    Thu thập toàn bộ các cặp (question, candidate_chunk) duy nhất từ bước Hybrid RRF
    của các cấu hình thực nghiệm, sắp xếp theo độ dài để tối ưu hóa padding trên CPU
    và chạy suy luận batch trên BAAI/bge-reranker-base.
    """
    unique_pairs_map: dict[tuple[str, str], list[str]] = {}
    for emb_model in ("paraphrase-multilingual-MiniLM-L12-v2", "vinai/phobert-base-v2", "offline-ngram-384"):
        ensure_model_collection_indexed(emb_model)
        for q_item in items:
            q_text = q_item["question"]
            candidates = retrieve_with_sources(
                query=q_text,
                top_k=10,
                filter_category=q_item["category"],
                retrieval_mode="hybrid",
                embedding_model=emb_model,
            )
            for cand in candidates[:10]:
                c_text = cand.get("content", "")
                if c_text and (q_text, c_text) not in unique_pairs_map:
                    unique_pairs_map[(q_text, c_text)] = [q_text, c_text]

    if unique_pairs_map:
        sorted_pairs = sorted(unique_pairs_map.values(), key=lambda p: len(p[0]) + len(p[1]))
        get_reranker().predict(sorted_pairs)


def run_ragas_benchmark(sample_size: int | None = None) -> dict[str, Any]:
    """
    Chạy thực nghiệm tự động trên bộ Ground-Truth 80 câu đối với 5 cấu hình truy xuất & mô hình nhúng:
      - Config 1: Standard Dense Vector Search (paraphrase-multilingual-MiniLM-L12-v2, 384-d)
      - Config 2: Hybrid Search Dense + BM25 Okapi RRF k=60 (paraphrase-multilingual-MiniLM-L12-v2, 384-d)
      - Config 3: Hybrid Search + Neural Cross-Encoder Reranker (paraphrase-multilingual-MiniLM-L12-v2 + BAAI/bge-reranker-base)
      - Config 4: Hybrid Search + Neural Cross-Encoder Reranker (vinai/phobert-base-v2 768-d + BAAI/bge-reranker-base)
      - Config 5: Hybrid Search + Neural Cross-Encoder Reranker (offline-ngram-384 + BAAI/bge-reranker-base)
    Kết quả được lưu ra JSON, báo cáo Markdown và biểu đồ SVG.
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
    cp_improvement_pct = round(((proposed_cp - baseline_cp) / max(0.0001, baseline_cp)) * 100.0, 2)

    evaluation_payload = {
        "benchmark_name": "KLTN-0006 Neural RAG Evaluation (80 Ground-Truth Q&A)",
        "evaluated_at": datetime.now().isoformat(),
        "dataset_size": len(items),
        "runtime_components": runtime,
        "measured_metrics": ["context_precision", "context_recall", "faithfulness", "answer_relevance"],
        "acceptance_criteria_verification": {
            "faithfulness_proposed": proposed_faith,
            "faithfulness_target": 0.90,
            "faithfulness_passed": proposed_faith >= 0.90,
            "context_precision_baseline": baseline_cp,
            "context_precision_proposed": proposed_cp,
            "context_precision_improvement_pct": cp_improvement_pct,
            "target_cp_improvement_pct": 15.0,
            "cp_improvement_passed": cp_improvement_pct >= 15.0,
        },
        "configurations": configs_summary,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(RESULTS_JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(evaluation_payload, f, ensure_ascii=False, indent=2)

    with open(BAR_CHART_SVG_FILE, "w", encoding="utf-8") as f:
        f.write(_generate_bar_chart_svg(configs_summary))
    with open(RADAR_CHART_SVG_FILE, "w", encoding="utf-8") as f:
        f.write(_generate_radar_chart_svg(configs_summary))

    report_lines = [
        "# BÁO CÁO THỰC NGHIỆM ĐỐI SÁNH ĐỊNH LƯỢNG HỆ THỐNG RAG (KLTN-0006)",
        f"- **Thời gian thực thi:** `{evaluation_payload['evaluated_at']}`",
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
        "## 3. Đối chiếu Tiêu chí Nghiệm thu (Acceptance Criteria SCRUM-65)",
        f"- **Mức tăng Context Precision (Config 3 so với Config 1 Baseline):** `{cp_improvement_pct:+.2f}%` "
        f"(Từ `{baseline_cp:.4f}` lên `{proposed_cp:.4f}`; mục tiêu `>= +15.0%`).",
        f"- **Faithfulness của Config 3 (Hybrid + Neural BGE-Reranker):** `{proposed_faith:.4f}` (mục tiêu `>= 0.90`).",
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
