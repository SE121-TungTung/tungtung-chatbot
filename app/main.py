import logging
from fastapi import FastAPI
from app.api import chat, ingest, evaluation

# Suppress Hugging Face transformers tokenization warnings
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)

app = FastAPI(title="English Center Chatbot - Advanced RAG Service")


@app.get("/")
@app.get("/health")
def read_root():
    return {"status": "ok", "service": "TungTung Chatbot API (Hybrid Search + Reranker + RAGAs)"}


app.include_router(chat.router)
app.include_router(ingest.router)
app.include_router(evaluation.router)
