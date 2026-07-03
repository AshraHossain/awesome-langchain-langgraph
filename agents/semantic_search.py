"""Semantic search over the directory using local embeddings.

Finds resources by meaning, not keywords: "vector database" matches
Chroma/Weaviate entries even if neither phrase appears verbatim.

Usage:
    pip install -r agents/requirements.txt
    python agents/semantic_search.py --build          # embed once, cache to disk
    python agents/semantic_search.py "vector database"

The ranking math is pure Python (cosine over ~50 vectors — no numpy
needed) so it's unit-tested without downloading the embedding model.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "resources.json"
INDEX = Path(__file__).resolve().parent / "embeddings.json"
MODEL_NAME = "all-MiniLM-L6-v2"  # ponytail: small local model, no API key; swap for an API embedder if quality matters


# ---------------------------------------------------------------- pure logic

def corpus() -> list[dict]:
    """Flatten resources.json into [{name, url, text, category}]."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    out = []
    for cat in data["categories"]:
        for res in cat["resources"]:
            out.append({
                "name": res["name"],
                "url": res["url"],
                "category": cat["title"],
                "text": f"{res['name']}. {res['description']}",
            })
    return out


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def rank(query_vec: list[float], vectors: list[list[float]], k: int = 5) -> list[tuple[int, float]]:
    """Return (index, score) of the top-k most similar vectors."""
    scored = [(i, cosine(query_vec, v)) for i, v in enumerate(vectors)]
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------- model I/O

def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


def build_index() -> int:
    docs = corpus()
    vecs = _model().encode([d["text"] for d in docs]).tolist()
    INDEX.write_text(json.dumps({"model": MODEL_NAME, "docs": docs, "vectors": vecs}), encoding="utf-8")
    return len(docs)


def search(query: str, k: int = 5) -> list[dict]:
    if not INDEX.exists():
        raise SystemExit("No index. Run: python agents/semantic_search.py --build")
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    qvec = _model().encode([query])[0].tolist()
    hits = rank(qvec, idx["vectors"], k)
    return [{**idx["docs"][i], "score": round(s, 3)} for i, s in hits]


def main() -> int:
    if len(sys.argv) < 2:
        print('usage: python agents/semantic_search.py --build | "query"')
        return 2
    if sys.argv[1] == "--build":
        n = build_index()
        print(f"Indexed {n} resources -> {INDEX.name}")
        return 0
    for hit in search(" ".join(sys.argv[1:])):
        print(f"{hit['score']:.3f}  {hit['name']} [{hit['category']}]\n       {hit['url']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
