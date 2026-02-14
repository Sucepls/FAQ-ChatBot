import re

from langdetect import DetectorFactory, LangDetectException, detect

DetectorFactory.seed = 0

PERSIAN_SCRIPT_RE = re.compile(r"[\u0600-\u06FF]")


def detect_language(text: str) -> str:
    if not text or not text.strip():
        return "en"
    if PERSIAN_SCRIPT_RE.search(text):
        return "fa"
    try:
        lang = detect(text)
    except LangDetectException:
        return "en"
    return "fa" if lang in {"fa", "ar", "ur"} else "en"
