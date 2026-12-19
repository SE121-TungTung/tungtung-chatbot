import asyncio
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api import chat, ingest, evaluation

# Suppress Hugging Face transformers tokenization warnings
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)


def _warmup_rag_and_models() -> None:
    """Làm nóng chỉ mục Qdrant, SentenceTransformer, BM25 và Reranker khi khởi động server."""
    from app.rag.store import ensure_knowledge_base_indexed, get_embedding
    from app.rag.retriever import _get_bm25_index, get_reranker

    ensure_knowledge_base_indexed()
    get_embedding("warmup")
    _get_bm25_index(filter_audiences=["public", "student"])
    _get_bm25_index(filter_audiences=["public", "teacher"])
    get_reranker()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("SKIP_STARTUP_WARMUP", "0") != "1":
        try:
            await asyncio.to_thread(_warmup_rag_and_models)
        except Exception as warmup_err:
            print(f"Warning: Startup warmup skipped due to error: {warmup_err}")
    yield


app = FastAPI(title="English Center Chatbot - Advanced RAG Service", lifespan=lifespan)


@app.get("/")
@app.get("/health")
def read_root():
    from app.rag.store import VECTOR_BACKEND_MODE
    return {
        "status": "ok",
        "service": "TungTung Chatbot API (Hybrid Search + Reranker + Agent + RAGAs)",
        "vector_store_mode": VECTOR_BACKEND_MODE,
    }


app.include_router(chat.router)
app.include_router(ingest.router)
app.include_router(evaluation.router)
