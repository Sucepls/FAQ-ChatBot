import logging
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.chatbot import FAQChatbot
from src.config import CHAT_MODEL, EMBED_MODEL, KB_PATH, OPENAI_API_KEY, OPENAI_BASE_URL, VECTOR_DIR
from src.kb import load_kb
from src.language import detect_language

app = FastAPI(title="FAQ RAG Chatbot", version="1.0.0")
UI_DIR = Path(__file__).resolve().parent / "ui"
app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")
logger = logging.getLogger(__name__)

bot: FAQChatbot | None = None
startup_error: str | None = None


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, description="User question")
    base_url: str | None = Field(default=None, description="Optional OpenAI-compatible API base URL override")
    api_key: str | None = Field(default=None, description="Optional API key override")
    model: str | None = Field(default=None, description="Optional model name override")


class ChatResponse(BaseModel):
    answer: str
    language: str
    fallback_triggered: bool
    answer_source: str
    model_used: str | None = None
    base_url_used: str | None = None
    retrieval: list[dict]


class FAQItem(BaseModel):
    id: str
    category: str
    question_en: str
    question_fa: str


@app.on_event("startup")
def on_startup() -> None:
    global bot, startup_error
    try:
        bot = FAQChatbot()
        startup_error = None
    except Exception as exc:
        bot = None
        startup_error = str(exc)
        logger.exception("Chatbot startup failed")


@app.get("/health")
def health() -> dict[str, str | bool]:
    if bot is None:
        return {"status": "degraded", "ready": False, "reason": startup_error or "not_initialized"}
    return {"status": "ok", "ready": True}


@app.get("/health/details")
def health_details() -> dict:
    index_path = VECTOR_DIR / "index.faiss"
    meta_path = VECTOR_DIR / "meta.json"
    is_local_ollama = OPENAI_BASE_URL.startswith("http://localhost:11434") or OPENAI_BASE_URL.startswith("http://127.0.0.1:11434")
    auth_satisfied = bool(OPENAI_API_KEY) or is_local_ollama

    checks = {
        "chatbot_initialized": bot is not None,
        "llm_auth_satisfied_for_default_endpoint": auth_satisfied,
        "vector_dir_exists": VECTOR_DIR.exists(),
        "vector_index_exists": index_path.exists(),
        "vector_meta_exists": meta_path.exists(),
    }
    all_ready = all(checks.values())
    return {
        "status": "ok" if all_ready else "degraded",
        "ready": all_ready,
        "checks": checks,
        "startup_error": startup_error,
        "config": {
            "openai_base_url": OPENAI_BASE_URL,
            "chat_model": CHAT_MODEL,
            "embed_model": EMBED_MODEL,
            "vector_dir": str(VECTOR_DIR),
        },
    }


@app.get("/faqs", response_model=list[FAQItem])
def faqs() -> list[FAQItem]:
    items = load_kb(KB_PATH)
    return [
        FAQItem(
            id=item["id"],
            category=item["category"],
            question_en=item["question_en"],
            question_fa=item["question_fa"],
        )
        for item in items
    ]


@app.get("/")
def index() -> FileResponse:
    return FileResponse(UI_DIR / "index.html")


def _llm_overrides(req: ChatRequest) -> dict[str, str]:
    return {
        "base_url": req.base_url or "",
        "api_key": req.api_key or "",
        "model": req.model or "",
    }


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if bot is None:
        raise HTTPException(status_code=503, detail="Chatbot is not ready")
    try:
        result = bot.ask(req.question, llm_config=_llm_overrides(req))
    except Exception:
        logger.exception("Chat endpoint failed for an incoming question")
        lang = detect_language(req.question)
        result = {
            "answer": (
                "متاسفم، سرویس موقتاً در دسترس نیست. لطفاً چند دقیقه دیگر دوباره تلاش کنید."
                if lang == "fa"
                else "Sorry, the service is temporarily unavailable. Please try again in a few minutes."
            ),
            "language": lang,
            "fallback_triggered": True,
            "answer_source": "api_guard_fallback",
            "model_used": None,
            "base_url_used": None,
            "retrieval": [],
        }
    return ChatResponse(**result)


@app.post("/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    if bot is None:
        raise HTTPException(status_code=503, detail="Chatbot is not ready")

    def event_gen():
        try:
            for event in bot.stream(req.question, llm_config=_llm_overrides(req)):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception:
            logger.exception("Chat stream endpoint failed for an incoming question")
            lang = detect_language(req.question)
            fallback = (
                "متاسفم، سرویس موقتا در دسترس نیست. لطفا چند دقیقه دیگر دوباره تلاش کنید."
                if lang == "fa"
                else "Sorry, the service is temporarily unavailable. Please try again in a few minutes."
            )
            yield f"data: {json.dumps({'type': 'meta', 'language': lang, 'model_used': None, 'base_url_used': None}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'replace', 'text': fallback}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'answer_source': 'api_guard_fallback', 'fallback_triggered': True, 'retrieval': []}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")
