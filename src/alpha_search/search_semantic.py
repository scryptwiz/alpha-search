import numpy as np
from openai import OpenAI

from alpha_search.search import load_entries, project_root

EMBED_MOEDEL = "text-embedding-3-small"
CACHE_PATH = project_root() / "data" / "title_embeddings.npz"

def embed_texts(text: list[str], client:OpenAI) -> np.ndarray:
    """Embed strings. Returns shape (n, embedding_dimension)"""
    if not text:
        return np.zeros((0,0), dtype=np.float32)

    response = client.embeddings.create(
        input=text,
        model=EMBED_MOEDEL,
    )
    items = sorted(response.data, key=lambda x: x.index)
    return np.array([item.embedding for item in items], dtype=np.float32)


def embed_texts_batched(texts, client, batch_size=100) -> np.ndarray:
    parts = []
    for i in range(0, len(texts), batch_size):
        parts.append(embed_texts(texts[i : i + batch_size], client))
    return np.vstack(parts)


def ensure_title_index(client: OpenAI) -> tuple[list[dict], np.ndarray]:
    """Load cached title vectors, or embed all titles once and save."""
    entries = load_entries()

    if CACHE_PATH.exists():
        vectors = np.load(CACHE_PATH)["vectors"]
        return entries, vectors

    titles = [e["title"] for e in entries]
    vectors = embed_texts_batched(titles, client, batch_size=100)

    norms = np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12
    vectors = vectors / norms

    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE_PATH, vectors=vectors)
    return entries, vectors


def search_semantic(
    query: str,
    top_k: int = 10,
    *,
    client: OpenAI | None = None,
) -> list[dict]:
    """Rank Alpha titles by embedding similarity."""
    client = client or OpenAI()
    entries, matrix = ensure_title_index(client)

    q = embed_texts([query], client)[0]
    q = q / (np.linalg.norm(q) + 1e-12)

    scores = matrix @ q  # cosine, because both are normalized
    order = np.argsort(scores)[::-1][:top_k]

    return [
        {**entries[int(i)], "score": float(scores[int(i)])}
        for i in order
    ]