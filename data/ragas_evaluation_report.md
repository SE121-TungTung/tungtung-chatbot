# BÁO CÁO THỰC NGHIỆM ĐỐI SÁNH ĐỊNH LƯỢNG HỆ THỐNG RAG (KLTN-0006 v2)
- **Thời gian thực thi:** `2026-12-19T15:46:16.642750`
- **Phiên bản Chunking:** `v2.4_contextual_md` (Contextual Markdown Headers + Multi-Facet Sub-Query RRF)
- **Bộ dữ liệu chuẩn (Ground-Truth):** `80` câu hỏi (`fact_retrieval` + `multi_hop`).
- **Mô hình nhúng chính:** `SentenceTransformer (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, 384-d)`
- **Mô hình nhúng đối sánh:** `SentenceTransformer (vinai/phobert-base-v2, 768-d)`
- **Mô hình Reranker thực tế:** `CachedCrossEncoder -> BAAI/bge-reranker-base (Neural XLM-RoBERTa CrossEncoder)`

## 1. Bảng kết quả tổng hợp 4 chỉ số trên 5 cấu hình

| Cấu hình | Chế độ truy xuất | Mô hình Embedding | Context Precision | Context Recall | Faithfulness | Answer Relevance |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12) | `standard` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.6203** | **0.7902** | **0.8761** | **0.7339** |
| Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12) | `hybrid` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.7457** | **0.8593** | **0.8857** | **0.7603** |
| Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12) | `hybrid_rerank` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.9300** | **0.9133** | **0.9129** | **0.7666** |
| Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d) | `hybrid_rerank` | `vinai/phobert-base-v2` | **0.9067** | **0.8991** | **0.9067** | **0.7613** |
| Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d) | `hybrid_rerank` | `offline-ngram-384` | **0.9246** | **0.9186** | **0.9124** | **0.7667** |

## 2. Phân rã theo loại câu hỏi (Fact Retrieval vs Multi-hop Reasoning)

| Cấu hình | Fact Retrieval CP | Fact Retrieval Recall | Multi-hop CP | Multi-hop Recall |
| :--- | :---: | :---: | :---: | :---: |
| Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12) | 0.6392 | 0.8334 | 0.6014 | 0.7470 |
| Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12) | 0.7792 | 0.8959 | 0.7123 | 0.8227 |
| Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12) | 0.9332 | 0.9418 | 0.9268 | 0.8848 |
| Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d) | 0.9051 | 0.9328 | 0.9082 | 0.8654 |
| Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d) | 0.9214 | 0.9533 | 0.9278 | 0.8839 |

## 3. Đánh giá Độc lập bằng Gemini LLM-as-a-Judge (Config 3 Proposed)
- **Mô hình Generator:** `gemini-2.5-flash` | **Mô hình Judge:** `gemini-2.5-flash`
- **Số câu đã chấm:** `80/80`
- **Context Precision:** `0.8996` | **Context Recall:** `0.7656` | **Faithfulness:** `0.9994` | **Answer Relevance:** `0.9587`
- **Phân rã Judge:** `fact_retrieval` (Recall `0.7475`, Faith `1.0000`) | `multi_hop` (Recall `0.7838`, Faith `0.9988`)

## 4. Đối chiếu Tiêu chí Nghiệm thu (Acceptance Criteria)
- **Mức tăng Context Precision (Config 3 so với Config 1 Baseline):** `+49.93%` (Từ `0.6203` lên `0.9300`; mục tiêu `>= +15.0%`).
- **Multi-hop Context Recall (Config 3):** `0.8848` (mục tiêu `> 0.88`).
- **Faithfulness của Config 3 (Hybrid + Neural BGE-Reranker):** `0.9129` (mục tiêu `> 0.90`).
