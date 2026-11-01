# BÁO CÁO THỰC NGHIỆM ĐỐI SÁNH ĐỊNH LƯỢNG HỆ THỐNG RAG (KLTN-0006)
- **Thời gian thực thi:** `2026-11-01T18:23:15.820824`
- **Bộ dữ liệu chuẩn (Ground-Truth):** `80` câu hỏi (`fact_retrieval` + `multi_hop`).
- **Mô hình nhúng chính:** `SentenceTransformer (sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, 384-d)`
- **Mô hình nhúng đối sánh:** `SentenceTransformer (vinai/phobert-base-v2, 768-d)`
- **Mô hình Reranker thực tế:** `CachedCrossEncoder -> BAAI/bge-reranker-base (Neural XLM-RoBERTa CrossEncoder)`

## 1. Bảng kết quả tổng hợp 4 chỉ số trên 5 cấu hình

| Cấu hình | Chế độ truy xuất | Mô hình Embedding | Context Precision | Context Recall | Faithfulness | Answer Relevance |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12) | `standard` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.5767** | **0.7116** | **0.8448** | **0.7605** |
| Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12) | `hybrid` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.7465** | **0.8371** | **0.8777** | **0.7994** |
| Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12) | `hybrid_rerank` | `paraphrase-multilingual-MiniLM-L12-v2` | **0.8969** | **0.8563** | **0.8922** | **0.7975** |
| Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d) | `hybrid_rerank` | `vinai/phobert-base-v2` | **0.8587** | **0.8580** | **0.8894** | **0.7845** |
| Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d) | `hybrid_rerank` | `offline-ngram-384` | **0.9017** | **0.8738** | **0.8941** | **0.7962** |

## 2. Phân rã theo loại câu hỏi (Fact Retrieval vs Multi-hop Reasoning)

| Cấu hình | Fact Retrieval CP | Fact Retrieval Recall | Multi-hop CP | Multi-hop Recall |
| :--- | :---: | :---: | :---: | :---: |
| Config 1 (Baseline: Standard Dense RAG - Multilingual MiniLM-L12) | 0.5910 | 0.7837 | 0.5625 | 0.6396 |
| Config 2 (Hybrid Search: Dense + BM25 RRF - Multilingual MiniLM-L12) | 0.7646 | 0.9035 | 0.7285 | 0.7707 |
| Config 3 (Proposed: Hybrid + Neural BGE-Reranker - Multilingual MiniLM-L12) | 0.9604 | 0.9235 | 0.8333 | 0.7891 |
| Config 4 (Hybrid + Neural BGE-Reranker - VinAI PhoBERT-base-v2 768d) | 0.9167 | 0.9288 | 0.8007 | 0.7872 |
| Config 5 (Ablation: Hybrid + Neural BGE-Reranker - Lexical N-Gram 384d) | 0.9701 | 0.9412 | 0.8333 | 0.8065 |

## 3. Đối chiếu Tiêu chí Nghiệm thu (Acceptance Criteria SCRUM-65)
- **Mức tăng Context Precision (Config 3 so với Config 1 Baseline):** `+55.52%` (Từ `0.5767` lên `0.8969`; mục tiêu `>= +15.0%`).
- **Faithfulness của Config 3 (Hybrid + Neural BGE-Reranker):** `0.8922` (mục tiêu `>= 0.90`).
