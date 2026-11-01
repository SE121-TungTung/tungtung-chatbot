import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "dev-key")

# Default Embedding & Reranker models (aligned with KLTN-0006 Spec)
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
SUPPORTED_EMBEDDING_MODELS = {
    "paraphrase-multilingual-MiniLM-L12-v2": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "all-MiniLM-L6-v2": "sentence-transformers/all-MiniLM-L6-v2",
    "vinai/phobert-base-v2": "vinai/phobert-base-v2",
    "BAAI/bge-m3": "BAAI/bge-m3",
    "offline-ngram-384": "offline-ngram-384",
    "text-embedding-3-small": "text-embedding-3-small",
}

RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-base")
FALLBACK_RERANKER_MODEL = "itdainb/PhoRanker"

# RRF & Retrieval Hyperparameters
RRF_K = int(os.getenv("RRF_K", "60"))
INITIAL_CANDIDATE_K = int(os.getenv("INITIAL_CANDIDATE_K", "20"))
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "4"))
RELEVANCE_SCORE_THRESHOLD = float(os.getenv("RELEVANCE_SCORE_THRESHOLD", "-2.5"))

# Qdrant Configuration
QDRANT_URL = os.getenv("QDRANT_URL")  # Trống nếu chạy local SQLite/Disk
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "tungtung_docs")
