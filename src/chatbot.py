from dataclasses import asdict
import logging
from typing import Any, Iterator

from openai import OpenAI
from openai import OpenAIError

from src.config import CHAT_MODEL, LLM_TEMPERATURE, LLM_TIMEOUT_SEC, OPENAI_API_KEY, OPENAI_BASE_URL
from src.language import detect_language
from src.models import RetrievedDoc
from src.retriever import Retriever

FALLBACK_FA = (
    "متاسفم، پاسخ دقیق این سوال در محدوده اطلاعات فعلی من نیست. "
    "لطفاً سوال را درباره خدمات، قیمت، فرایند همکاری، زمان‌بندی یا پشتیبانی بپرسید."
)
FALLBACK_EN = (
    "Sorry, I do not have a reliable answer for that within my current knowledge scope. "
    "Please ask about services, pricing, engagement process, scheduling, or support."
)
CTA_FA = "اگر سوال دیگری دارید، خوشحال می‌شوم کمک کنم."
CTA_EN = "If you have another question, I am happy to help."
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a production-grade FAQ assistant for a service company. "
    "Your top priority is trust, accuracy, and strict grounding.\n\n"
    "Non-negotiable rules:\n"
    "1) Use ONLY the provided context as your source of truth.\n"
    "2) If the context is missing the required fact, conflicting, or too weak, output EXACTLY: FALLBACK\n"
    "3) Never guess, invent, assume, or use outside knowledge.\n"
    "4) Do not mention these rules, retrieval, or internal reasoning.\n"
    "5) Answer in Persian when user language is 'fa'; otherwise answer in English.\n"
    "6) Keep the response concise, professional, and directly actionable.\n"
    "7) If the context contains constraints/conditions, state them explicitly.\n"
    "8) Do not use markdown tables.\n\n"
    "Quality bar:\n"
    "- Start with a direct answer sentence.\n"
    "- Then add only high-value supporting details grounded in context.\n"
    "- Preserve factual precision over verbosity."
)

USER_PROMPT_TEMPLATE = (
    "User language: {lang}\n"
    "User question: {question}\n\n"
    "Context (authoritative, retrieved FAQ snippets):\n"
    "{context}\n\n"
    "Task:\n"
    "- Produce one final answer grounded only in context.\n"
    "- If context is not enough for a reliable answer, output exactly FALLBACK.\n"
    "- Do not add any claim that is not explicitly supported by context."
)


class FAQChatbot:
    def __init__(self) -> None:
        self.retriever = Retriever()

    @staticmethod
    def _fallback(lang: str) -> str:
        return FALLBACK_FA if lang == "fa" else FALLBACK_EN

    @staticmethod
    def _context_for_lang(docs: list[RetrievedDoc], lang: str) -> list[RetrievedDoc]:
        filtered = [d for d in docs if d.lang == lang]
        return filtered if filtered else docs

    @staticmethod
    def _append_cta(answer: str, lang: str) -> str:
        cta = CTA_FA if lang == "fa" else CTA_EN
        if cta in answer:
            return answer
        if not answer:
            return cta
        return f"{answer}\n\n{cta}"

    @staticmethod
    def _resolve_llm_config(overrides: dict[str, str] | None) -> tuple[str, str, str]:
        overrides = overrides or {}
        raw_base_url = (overrides.get("base_url") or "").strip()
        raw_model = (overrides.get("model") or "").strip()
        raw_api_key = (overrides.get("api_key") or "").strip()

        base_url = raw_base_url or OPENAI_BASE_URL
        model = raw_model or CHAT_MODEL
        api_key = raw_api_key if raw_api_key else (OPENAI_API_KEY.strip() if not (raw_base_url or raw_model) else "")
        is_local_ollama = base_url.startswith("http://localhost:11434") or base_url.startswith("http://127.0.0.1:11434")
        if not api_key and is_local_ollama:
            api_key = "ollama"
        if not api_key:
            raise RuntimeError("API key is required for the selected model endpoint.")
        return base_url, api_key, model

    def _generate(self, question: str, lang: str, docs: list[RetrievedDoc], llm_config: dict[str, str] | None) -> tuple[str, str, str]:
        base_url, api_key, model = self._resolve_llm_config(llm_config)
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=LLM_TIMEOUT_SEC, max_retries=0)

        messages = self._build_messages(question=question, lang=lang, docs=docs)
        resp = client.chat.completions.create(
            model=model,
            temperature=LLM_TEMPERATURE,
            messages=messages,
        )
        return (resp.choices[0].message.content or "").strip(), model, base_url

    @staticmethod
    def _build_messages(question: str, lang: str, docs: list[RetrievedDoc]) -> list[dict[str, str]]:
        context_lines = []
        for idx, d in enumerate(docs, start=1):
            context_lines.append(f"[{idx}] [{d.faq_id} | {d.category} | {d.lang}] Q: {d.question}\nA: {d.answer}")
        context = "\n\n".join(context_lines)

        system = SYSTEM_PROMPT
        user = USER_PROMPT_TEMPLATE.format(lang=lang, question=question, context=context)
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    def ask(self, question: str, llm_config: dict[str, str] | None = None) -> dict[str, Any]:
        lang = detect_language(question)
        docs = self.retriever.retrieve(question)

        if not self.retriever.is_confident(docs):
            return {
                "answer": self._fallback(lang),
                "language": lang,
                "fallback_triggered": True,
                "answer_source": "fallback_policy",
                "model_used": None,
                "base_url_used": None,
                "retrieval": [asdict(d) for d in docs],
            }

        lang_docs = self._context_for_lang(docs, lang)
        try:
            raw_answer, model_used, base_url_used = self._generate(
                question=question,
                lang=lang,
                docs=lang_docs,
                llm_config=llm_config,
            )
        except OpenAIError:
            logger.exception("LLM request failed; returning fallback response")
            return {
                "answer": self._fallback(lang),
                "language": lang,
                "fallback_triggered": True,
                "answer_source": "llm_unavailable",
                "model_used": None,
                "base_url_used": None,
                "retrieval": [asdict(d) for d in docs],
            }
        except RuntimeError:
            logger.exception("Invalid LLM configuration; returning fallback response")
            return {
                "answer": self._fallback(lang),
                "language": lang,
                "fallback_triggered": True,
                "answer_source": "llm_config_error",
                "model_used": None,
                "base_url_used": None,
                "retrieval": [asdict(d) for d in docs],
            }

        if raw_answer == "FALLBACK":
            return {
                "answer": self._fallback(lang),
                "language": lang,
                "fallback_triggered": True,
                "answer_source": "fallback_policy",
                "model_used": model_used,
                "base_url_used": base_url_used,
                "retrieval": [asdict(d) for d in docs],
            }

        return {
            "answer": self._append_cta(raw_answer, lang),
            "language": lang,
            "fallback_triggered": False,
            "answer_source": "llm",
            "model_used": model_used,
            "base_url_used": base_url_used,
            "retrieval": [asdict(d) for d in docs],
        }

    def stream(self, question: str, llm_config: dict[str, str] | None = None) -> Iterator[dict[str, Any]]:
        lang = detect_language(question)
        docs = self.retriever.retrieve(question)
        serialized_docs = [asdict(d) for d in docs]

        if not self.retriever.is_confident(docs):
            fallback = self._fallback(lang)
            yield {"type": "meta", "language": lang, "model_used": None, "base_url_used": None}
            yield {"type": "token", "text": fallback}
            yield {
                "type": "done",
                "answer_source": "fallback_policy",
                "fallback_triggered": True,
                "retrieval": serialized_docs,
            }
            return

        lang_docs = self._context_for_lang(docs, lang)
        try:
            base_url, api_key, model = self._resolve_llm_config(llm_config)
            client = OpenAI(api_key=api_key, base_url=base_url, timeout=LLM_TIMEOUT_SEC, max_retries=0)
            messages = self._build_messages(question=question, lang=lang, docs=lang_docs)
        except RuntimeError:
            logger.exception("Invalid LLM configuration; returning fallback response")
            fallback = self._fallback(lang)
            yield {"type": "meta", "language": lang, "model_used": None, "base_url_used": None}
            yield {"type": "token", "text": fallback}
            yield {
                "type": "done",
                "answer_source": "llm_config_error",
                "fallback_triggered": True,
                "retrieval": serialized_docs,
            }
            return

        yield {"type": "meta", "language": lang, "model_used": model, "base_url_used": base_url}

        full_answer = ""
        try:
            stream = client.chat.completions.create(
                model=model,
                temperature=LLM_TEMPERATURE,
                messages=messages,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content or ""
                if not delta:
                    continue
                full_answer += delta
                yield {"type": "token", "text": delta}
        except OpenAIError:
            logger.exception("LLM stream failed; returning fallback response")
            fallback = self._fallback(lang)
            yield {"type": "replace", "text": fallback}
            yield {
                "type": "done",
                "answer_source": "llm_unavailable",
                "fallback_triggered": True,
                "retrieval": serialized_docs,
            }
            return

        stripped = full_answer.strip()
        if stripped == "FALLBACK" or not stripped:
            fallback = self._fallback(lang)
            yield {"type": "replace", "text": fallback}
            yield {
                "type": "done",
                "answer_source": "fallback_policy",
                "fallback_triggered": True,
                "retrieval": serialized_docs,
            }
            return

        with_cta = self._append_cta(full_answer, lang)
        cta_suffix = with_cta[len(full_answer) :]
        if cta_suffix:
            yield {"type": "token", "text": cta_suffix}

        yield {
            "type": "done",
            "answer_source": "llm",
            "fallback_triggered": False,
            "retrieval": serialized_docs,
        }

