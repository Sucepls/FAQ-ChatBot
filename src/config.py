from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "ollama")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen3:4b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-mpnet-base-v2")

VECTOR_DIR = Path(os.getenv("VECTOR_DIR", str(DATA_DIR / "vectorstore")))
KB_PATH = DATA_DIR / "faq_knowledge.json"

TOP_K = int(os.getenv("TOP_K", "4"))
MIN_RETRIEVAL_SCORE = float(os.getenv("MIN_RETRIEVAL_SCORE", "0.52"))
LLM_TIMEOUT_SEC = float(os.getenv("LLM_TIMEOUT_SEC", "25"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
