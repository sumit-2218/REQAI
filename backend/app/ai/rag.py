"""Lightweight project-scoped retrieval (TF-IDF). Chunks are supplied per project, so isolation is by construction.
Swap `retrieve` for an embedding-based retriever later without touching callers."""
import math
from collections import Counter

from app.ai.text import tokens


def retrieve(query: str, chunks: list[str], k: int = 4, min_score: float = 0.0) -> list[str]:
    q = tokens(query)
    if not q or not chunks:
        return []
    docs = [Counter(tokens(c)) for c in chunks]
    n = len(docs)
    df: Counter = Counter()
    for d in docs:
        df.update(d.keys())
    scored = []
    for chunk, d in zip(chunks, docs):
        total = sum(d.values()) or 1
        score = sum((d[t] / total) * math.log(1 + n / (1 + df[t])) for t in set(q) if t in d)
        if score > min_score:
            scored.append((score, chunk))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:k]]
