# alpha-search

Ask questions against [Alpha reading list](https://gloryolusola.com/alpha): extract search keywords, retrieve relevant titles (keyword, BM25, semantic, or hybrid), fetch article text on demand, and answer with citations.

This is a learning project for retrieval + grounded LLM answers — not fine-tuning. Article bodies are fetched only when needed; title embeddings are cached locally.

## Pipeline

```text
question
  → extract_search_query (keywords)
  → search (basic / BM25 / semantic / hybrid)
  → fetch_top_results (on-demand page text)
  → answer_from_sources (gpt-4o-mini + citations)
```

| Search | Module | Idea |
| --- | --- | --- |
| Basic | `search.py` | Title word-overlap (Algo 0) |
| BM25 | `search_bm25.py` | Sparse keyword ranking |
| Semantic | `search_semantic.py` | Dense embeddings on titles |
| Hybrid | `search_hybrid.py` | BM25 + semantic fused with RRF |

## Project layout

```text
alpha-search/
├── data/
│   ├── alpha_entries.txt       # scraped Alpha URL + title list
│   └── title_embeddings.npz    # cached OpenAI title vectors
├── notebooks/
│   ├── 01_fetch.ipynb          # scrape Alpha → alpha_entries.txt
│   ├── 02_agent.ipynb          # basic search → fetch → answer
│   ├── 03_bm25_agent.ipynb     # BM25 pipeline
│   ├── 04_semantic_agent.ipynb # semantic pipeline
│   └── 05_hybrid_agent.ipynb   # hybrid (RRF) pipeline
├── src/alpha_search/
│   ├── search.py               # load_entries, search_alpha
│   ├── search_bm25.py
│   ├── search_semantic.py
│   ├── search_hybrid.py
│   ├── fetch.py                # fetch_url, fetch_top_results
│   ├── context.py              # build_context for prompts
│   └── llm.py                  # extract_search_query, answer_from_sources
└── pyproject.toml
```

## Setup

```bash
uv sync
uv run playwright install chromium   # only needed to re-scrape Alpha
```

Create a `.env` (not committed):

```bash
OPENAI_API_KEY=sk-...
```

Install the package editable (if needed):

```bash
uv sync
```

Imports resolve from `src/alpha_search` when the project env is active.

## Quick start (hybrid)

```python
from dotenv import load_dotenv
from openai import OpenAI

from alpha_search.llm import extract_search_query, answer_from_sources
from alpha_search.search_hybrid import search_hybrid
from alpha_search.fetch import fetch_top_results

load_dotenv()
client = OpenAI()

question = "Why did Nvidia acqui-hire Groq?"
query = extract_search_query(question, client=client)
results = search_hybrid(query, client=client)
pages = fetch_top_results(results, n=3)
print(answer_from_sources(question, pages, client=client))
```

Or run the notebooks in order — `05_hybrid_agent.ipynb` is the full hybrid path.

**Note:** First semantic/hybrid run builds `data/title_embeddings.npz` (embeds all titles once). Later runs load the cache. Rebuild that file if you refresh `alpha_entries.txt`.

## Design notes

- **No fine-tuning** — retrieval + grounded generation only.
- **Titles only for vectors** — cheap semantic search; full pages fetched after ranking.
- **Failed fetches** return `{ok: False, error: ...}` so one blocked URL does not crash the batch.
- Answers must cite `Title — URL` from provided sources only.
