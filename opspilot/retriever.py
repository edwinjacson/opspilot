"""Find the runbook sections most relevant to a question."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .ingest import Chunk


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Hit]: ...


def _index_text(chunk: Chunk) -> str:
    # Titles and section names carry a lot of the meaning in runbooks, so they are indexed too.
    return f"{chunk.title}\n{chunk.section}\n{chunk.text}"


class TfidfRetriever:
    """Keyword retrieval. Needs no cloud access, so it is the default for local runs and CI."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([_index_text(c) for c in chunks])

    def search(self, query: str, k: int) -> list[Hit]:
        scores = (self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel()
        order = np.argsort(-scores)[:k]
        return [Hit(self.chunks[i], float(scores[i])) for i in order if scores[i] > 0]


class BedrockEmbeddingRetriever:
    """Semantic retrieval with Amazon Titan embeddings. Embeddings are computed once at start-up."""

    def __init__(self, chunks: list[Chunk], client, model_id: str):
        self.chunks = chunks
        self.client = client
        self.model_id = model_id
        vectors = np.array([self._embed(_index_text(c)) for c in chunks], dtype=np.float32)
        self.matrix = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def _embed(self, text: str) -> list[float]:
        response = self.client.invoke_model(
            modelId=self.model_id,
            body=json.dumps({"inputText": text[:8000], "normalize": True}),
            contentType="application/json",
            accept="application/json",
        )
        return json.loads(response["body"].read())["embedding"]

    def search(self, query: str, k: int) -> list[Hit]:
        q = np.array(self._embed(query), dtype=np.float32)
        q /= np.linalg.norm(q)
        scores = self.matrix @ q
        order = np.argsort(-scores)[:k]
        return [Hit(self.chunks[i], float(scores[i])) for i in order]
