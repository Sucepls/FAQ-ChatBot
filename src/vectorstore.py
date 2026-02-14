import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class LocalVectorStore:
    def __init__(self, embed_model_name: str):
        self.model = SentenceTransformer(embed_model_name)
        self.index: faiss.Index | None = None
        self.metadata: list[dict[str, Any]] = []

    def embed(self, texts: list[str]) -> np.ndarray:
        vectors = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        vectors = vectors.astype("float32")
        faiss.normalize_L2(vectors)
        return vectors

    def build(self, texts: list[str], metadata: list[dict[str, Any]]) -> None:
        if len(texts) != len(metadata):
            raise ValueError("texts and metadata must have same length")
        vectors = self.embed(texts)
        dim = vectors.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(vectors)
        self.metadata = metadata

    def save(self, directory: Path) -> None:
        if self.index is None:
            raise ValueError("Index is not built")
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(directory / "index.faiss"))
        with (directory / "meta.json").open("w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

    def load(self, directory: Path) -> None:
        self.index = faiss.read_index(str(directory / "index.faiss"))
        with (directory / "meta.json").open("r", encoding="utf-8") as f:
            self.metadata = json.load(f)

    def search(self, query: str, top_k: int) -> list[tuple[float, dict[str, Any]]]:
        if self.index is None:
            raise ValueError("Index is not loaded")
        q = self.embed([query])
        scores, ids = self.index.search(q, top_k)
        out: list[tuple[float, dict[str, Any]]] = []
        for score, idx in zip(scores[0], ids[0]):
            if idx < 0:
                continue
            out.append((float(score), self.metadata[int(idx)]))
        return out
