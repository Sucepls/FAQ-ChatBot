import json
from pathlib import Path
from typing import Any


def load_kb(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        items = json.load(f)
    if not isinstance(items, list):
        raise ValueError("Knowledge base must be a JSON list.")
    required = {"id", "category", "question_en", "answer_en", "question_fa", "answer_fa"}
    for item in items:
        missing = required - set(item.keys())
        if missing:
            raise ValueError(f"KB item missing fields: {missing}")
    return items
