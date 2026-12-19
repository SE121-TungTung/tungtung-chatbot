FROM python:3.11-slim

# 1. Set workdir & shared Hugging Face cache path for non-root HF Spaces runtime (UID 1000)
WORKDIR /app
ENV HF_HOME=/app/.cache/huggingface
ENV XDG_CACHE_HOME=/app/.cache
ENV USE_FAST_OFFLINE_RERANKER=1

# 2. Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 3. Copy requirements
COPY requirements.txt .

# 4. Install CPU-only PyTorch first, then python deps (smaller x86_64 image)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# 4b. Pre-download embedding model to avoid startup timeouts
RUN mkdir -p /app/.cache/huggingface && \
    python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')"

# 5. Copy source code; skip local Qdrant pre-index when running with external Qdrant container
COPY . .
ARG PREINDEX_LOCAL_QDRANT=0
RUN mkdir -p /app/data/qdrant /app/data/vectors && \
    if [ "$PREINDEX_LOCAL_QDRANT" = "1" ]; then \
      python -c "from app.rag.store import ensure_knowledge_base_indexed; ensure_knowledge_base_indexed()"; \
    fi && \
    chmod -R 777 /app/data /app/.cache

# 6. Expose port (HF / Docker internal uses 7860)
EXPOSE 7860

# 7. Run app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
