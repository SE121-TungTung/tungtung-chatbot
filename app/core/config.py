import os
from dotenv import load_dotenv

load_dotenv() 

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "dev-key")

EMBEDDING_MODEL = "all-MiniLM-L6-v2"

if not GEMINI_API_KEY:
    raise RuntimeError("Missing GEMINI_API_KEY")
