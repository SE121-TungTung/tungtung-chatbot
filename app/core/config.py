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
INITIAL_CANDIDATE_K = int(os.getenv("INITIAL_CANDIDATE_K", "28"))
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "5"))
RELEVANCE_SCORE_THRESHOLD = float(os.getenv("RELEVANCE_SCORE_THRESHOLD", "-2.5"))
CHUNKER_VERSION = "v2.4_contextual_md"

# Qdrant Configuration
QDRANT_URL = (os.getenv("QDRANT_URL") or "").strip()  # Trống nếu chạy local SQLite/Disk
QDRANT_API_KEY = (os.getenv("QDRANT_API_KEY") or "").strip()
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "tungtung_docs")
QDRANT_TIMEOUT = int(os.getenv("QDRANT_TIMEOUT", "20"))

# Redis Configuration (Optional centralized RPM/quota counter)
REDIS_URL = (os.getenv("REDIS_URL") or "").strip()

# Agent Core Configuration (KLTN-0007 / SCRUM-93)
AGENT_ENABLED = os.getenv("AGENT_ENABLED", "true").strip().lower() in ("1", "true", "yes", "on")
AGENT_MODEL = os.getenv("AGENT_MODEL", "gemini-3.8-flash")
MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "3"))
AGENT_MAX_LLM_CALLS = int(os.getenv("AGENT_MAX_LLM_CALLS", "4"))
AGENT_MAX_OUTPUT_TOKENS = int(os.getenv("AGENT_MAX_OUTPUT_TOKENS", "1024"))
AGENT_USER_RPM_LIMIT = int(os.getenv("AGENT_USER_RPM_LIMIT", "10"))
AGENT_USER_DAILY_LIMIT = int(os.getenv("AGENT_USER_DAILY_LIMIT", "60"))
BACKEND_GATEWAY_URL = os.getenv("BACKEND_GATEWAY_URL", "http://localhost:8000/api/v1")
