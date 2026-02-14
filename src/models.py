from dataclasses import dataclass


@dataclass
class RetrievedDoc:
    faq_id: str
    lang: str
    question: str
    answer: str
    score: float
    category: str
