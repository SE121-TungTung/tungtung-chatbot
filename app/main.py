from fastapi import FastAPI
from app.api import chat, ingest

app = FastAPI(title="English Center Chatbot")

app.include_router(chat.router)
app.include_router(ingest.router)
