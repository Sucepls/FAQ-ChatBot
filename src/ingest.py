from src.config import EMBED_MODEL, KB_PATH, VECTOR_DIR
from src.kb import load_kb
from src.vectorstore import LocalVectorStore


def build_index() -> None:
    kb = load_kb(KB_PATH)
    texts: list[str] = []
    metadata: list[dict] = []

    for item in kb:
        en_text = f"Q: {item['question_en']}\nA: {item['answer_en']}"
        fa_text = f"Q: {item['question_fa']}\nA: {item['answer_fa']}"

        texts.extend([en_text, fa_text])
        metadata.extend(
            [
                {
                    "faq_id": item["id"],
                    "category": item["category"],
                    "lang": "en",
                    "question": item["question_en"],
                    "answer": item["answer_en"],
                },
                {
                    "faq_id": item["id"],
                    "category": item["category"],
                    "lang": "fa",
                    "question": item["question_fa"],
                    "answer": item["answer_fa"],
                },
            ]
        )

    store = LocalVectorStore(EMBED_MODEL)
    store.build(texts=texts, metadata=metadata)
    store.save(VECTOR_DIR)
    print(f"Built index with {len(texts)} documents at: {VECTOR_DIR}")


if __name__ == "__main__":
    build_index()
