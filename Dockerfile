FROM python:3.11-slim

# 1. Set workdir & shared Hugging Face cache path for non-root HF Spaces runtime (UID 1000)
WORKDIR /app
ENV HF_HOME=/app/.cache/huggingface
ENV USE_FAST_OFFLINE_RERANKER=1

# 2. Install system deps (FAISS cần)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 3. Copy requirements
COPY requirements.txt .

# 4. Install python deps
RUN pip install --no-cache-dir -r requirements.txt

# 4b. Pre-download embedding & reranker models to avoid Hugging Face startup timeouts
RUN mkdir -p /app/.cache/huggingface && \
    python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')" && \
    python -c "from sentence_transformers import CrossEncoder; CrossEncoder('BAAI/bge-reranker-base')"

# 5. Copy source code, pre-index built-in corpus & ensure writable runtime directories for UID 1000
COPY . .
RUN mkdir -p /app/data/qdrant /app/data/vectors && \
    python -c "from app.rag.store import ensure_knowledge_base_indexed; ensure_knowledge_base_indexed()" && \
    chmod -R 777 /app/data /app/.cache

# 6. Expose port (HF dùng 7860)
EXPOSE 7860

# 7. Run app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
