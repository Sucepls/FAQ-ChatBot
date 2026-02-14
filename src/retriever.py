from src.config import EMBED_MODEL, MIN_RETRIEVAL_SCORE, TOP_K, VECTOR_DIR
from src.models import RetrievedDoc
from src.vectorstore import LocalVectorStore


class Retriever:
    def __init__(self) -> None:
        self.store = LocalVectorStore(EMBED_MODEL)
        self.store.load(VECTOR_DIR)

    def retrieve(self, question: str, top_k: int = TOP_K) -> list[RetrievedDoc]:
        raw = self.store.search(question, top_k=top_k)
        docs: list[RetrievedDoc] = []
        for score, meta in raw:
            docs.append(
                RetrievedDoc(
                    faq_id=meta["faq_id"],
                    lang=meta["lang"],
                    question=meta["question"],
                    answer=meta["answer"],
                    score=score,
                    category=meta["category"],
                )
            )
        return docs

    def is_confident(self, docs: list[RetrievedDoc]) -> bool:
        if not docs:
            return False
        return docs[0].score >= MIN_RETRIEVAL_SCORE
