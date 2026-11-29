from openai import OpenAI

from alpha_search.search_bm25 import search_bm25
from alpha_search.search_semantic import search_semantic


def rrf_fuse(result_lists: list[list[dict]], k: int = 60) -> list[dict]:
    """Merge ranked lists with Reciprocal Rank Fusion."""
    scores: dict[int, float] = {}
    meta: dict[int, dict] = {}
    for results in result_lists:
        for rank, item in enumerate(results, start=1):
            doc_id = item["id"]
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
            meta[doc_id] = item

    fused = [
        {**meta[doc_id], "score": score}
        for doc_id, score in scores.items()
    ]
    fused.sort(key=lambda x: x["score"], reverse=True)
    return fused


def search_hybrid(
    query: str,
    top_k: int = 10,
    *,
    client: OpenAI | None = None,
) -> list[dict]:
    """Rank Alpha titles with BM25 + semantic search fused by RRF."""
    sparse = search_bm25(query)
    dense = search_semantic(query, top_k=50, client=client)
    return rrf_fuse([sparse, dense])[:top_k]