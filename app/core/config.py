import os
from dotenv import load_dotenv

load_dotenv() 

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "dev-key")

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
RERANKER_MODEL = "envirnam/vietnamese-cross-encoder"

# Qdrant Configuration
QDRANT_URL = os.getenv("QDRANT_URL")  # Trống nếu chạy local SQLite/Disk
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "tungtung_docs")

if not GEMINI_API_KEY:
    raise RuntimeError("Missing GEMINI_API_KEY")
