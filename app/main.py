import logging
from fastapi import FastAPI
from app.api import chat, ingest

# Suppress Hugging Face transformers tokenization warnings
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)

app = FastAPI(title="English Center Chatbot")

@app.get("/")
def read_root():
    return {"status": "ok", "service": "TungTung Chatbot API"}

app.include_router(chat.router)
app.include_router(ingest.router)
