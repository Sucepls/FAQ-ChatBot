from src.config import KB_PATH
from src.kb import load_kb


def test_kb_has_minimum_faqs() -> None:
    kb = load_kb(KB_PATH)
    assert len(kb) >= 10


def test_kb_bilingual_fields_non_empty() -> None:
    kb = load_kb(KB_PATH)
    for item in kb:
        assert item["question_en"].strip()
        assert item["answer_en"].strip()
        assert item["question_fa"].strip()
        assert item["answer_fa"].strip()
