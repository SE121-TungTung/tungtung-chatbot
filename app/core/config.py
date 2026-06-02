import os
from dotenv import load_dotenv

load_dotenv() 

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "dev-key")

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RERANKER_MODEL = "itdainb/PhoRanker"

# Qdrant Configuration
QDRANT_URL = os.getenv("QDRANT_URL")  # Trống nếu chạy local SQLite/Disk
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "tungtung_docs")

if not GEMINI_API_KEY:
    raise RuntimeError("Missing GEMINI_API_KEY")
