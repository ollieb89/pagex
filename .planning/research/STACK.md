# Stack Research

**Domain:** Python vector/RAG search layer + MCP server for agent file indexer
**Researched:** 2026-02-23
**Confidence:** MEDIUM — core recommendations verified via Context7 and official docs; Python 3.14 compatibility issues flagged with HIGH confidence from GitHub issue evidence

---

## Critical Constraint: Python 3.14 Incompatibility

The existing stack runs Python 3.14.3 via Pixi/conda-forge. **This breaks multiple dependencies in the proposed stack:**

| Package | Python 3.14 Status | Evidence |
|---------|-------------------|---------|
| `mcp` SDK 1.26.0 | BROKEN — pydantic-core Rust build fails | GitHub issue #1451 on modelcontextprotocol/python-sdk |
| `fastmcp` 3.0.2 | BROKEN — requires `mcp`; same failure chain | Only declares support for Python 3.10–3.13 |
| `chromadb` 1.5.1 | BROKEN — hnswlib compilation fails; pydantic 2.12+ import errors | GitHub issues #5643, #5983, #5996 on chroma-core/chroma |
| `sentence-transformers` 5.2.3 | WORKS — PyTorch 2.10 added Python 3.14 support (Jan 2026) | pytorch/pytorch issue #156856, conda-forge blog |
| `sqlite-vec` 0.1.7a10 | LIKELY WORKS — pure C extension via ctypes; not pydantic-dependent | sqlite-vec PyPI page; no reported issues |

**Resolution:** Pin Python to 3.13 in pixi.toml for the new vector/MCP environment, or create a separate Pixi feature/environment. The existing pageindex pipeline can stay on 3.14; the new components run on 3.13. Pixi supports this with `[feature]` environments.

---

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| `sqlite-vec` | 0.1.6 stable / 0.1.7a10 pre | Vector storage + KNN search | Zero infrastructure — a single `.db` file. Pure C extension loads into any SQLite database. No server process. No config. Works as a pip install. The project's local-first constraint rules out ChromaDB (Python 3.14 broken, heavier runtime) and Qdrant/pgvector (require server processes). |
| `sentence-transformers` | 5.2.3 | Local embedding generation | Free, offline, no API cost. `all-MiniLM-L6-v2` (22M params, 384-dim) runs at 5–14k sentences/sec on CPU, handles 128–256 tokens well — exactly the size of agent skill/workflow files. PyTorch 2.10 now supports Python 3.14 making this the only viable local embedding option with confirmed 3.14 support. |
| `fastmcp` | 3.0.2 | MCP server for Claude Code integration | The canonical Python-first MCP framework. `@mcp.tool()` decorators generate schemas automatically. Integrates with Claude Code via `claude mcp add` or `fastmcp install claude-code`. **Requires Python 3.13 environment** — use the Pixi feature approach described below. |
| `mcp` | 1.26.0 | MCP protocol SDK (fastmcp dependency) | Official Anthropic/MCP SDK. FastMCP 3.x is now a separate package from Prefect that wraps this. Both have Python 3.14 issues; both require the Python 3.13 workaround. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `langchain-text-splitters` | >=0.3 | Structured chunking for .md and code files | Use `MarkdownHeaderTextSplitter` for .md skills/workflows, `RecursiveCharacterTextSplitter` with language param for .py/.ts/.js code. Avoids hand-rolling splitting logic. |
| `tiktoken` | 0.11.0 (already in stack) | Token counting for chunk size control | Already present; reuse for counting chunk sizes before embedding. |
| `click` | >=8.1 | CLI framework for `pagex search` command | Already likely available; use for CLI interface. Integrates cleanly with existing `run_pageindex.py` pattern. |
| `numpy` | >=2.0 | Float32 array handling for sqlite-vec | sqlite-vec accepts numpy float32 arrays directly via buffer protocol; no manual `struct.pack` needed when using numpy. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| Pixi feature environments | Separate Python 3.13 env for MCP/vector layer | Add `[feature.vector]` with `python = "3.13.*"` and the new deps; keeps Python 3.14 for existing pageindex code |
| `pytest` | Unit tests for index/search pipeline | Standard; add `pytest-asyncio` if MCP server tests needed |

---

## Installation

```bash
# For the vector + MCP feature environment (Python 3.13 — see pixi.toml note below)
pip install sqlite-vec==0.1.6
pip install sentence-transformers==5.2.3
pip install fastmcp==3.0.2
pip install langchain-text-splitters

# numpy is pulled in automatically by sentence-transformers

# pixi.toml addition to support Python 3.13 for this feature:
# [feature.vector.dependencies]
# python = "3.13.*"
#
# [feature.vector.pypi-dependencies]
# sqlite-vec = ">=0.1.6,<0.2"
# sentence-transformers = ">=5.2,<6"
# fastmcp = ">=3.0,<4"
# langchain-text-splitters = ">=0.3"
```

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| `sqlite-vec` | ChromaDB 1.5.1 | If Python 3.14 compatibility is fixed upstream and you want automatic persistence + built-in embedding function management. ChromaDB has a better DX story but is currently broken on Python 3.14. |
| `sqlite-vec` | Qdrant (local) | If corpus grows beyond ~100k files and you need HNSW-accelerated ANN with filtering. Qdrant runs as a local process via `qdrant` pip package. Overkill for personal local use. |
| `sqlite-vec` | pgvector + Neon | Never for this project — requires a PostgreSQL server. Violates local-first constraint. |
| `sentence-transformers` (local) | OpenAI `text-embedding-3-small` | If search quality on mixed code/prose is more important than cost and privacy. `text-embedding-3-small` costs $0.02/1M tokens (cheap at this scale) and produces 1536-dim embeddings. Use it if local embedding quality proves insufficient in testing. |
| `sentence-transformers` (local) | `BAAI/bge-base-en-v1.5` via sentence-transformers | Better MTEB benchmark scores than all-MiniLM-L6-v2 (768-dim vs 384-dim), same library, same zero-cost local execution. Tradeoff: 2x embedding dimension = 2x storage in sqlite-vec. Upgrade path if all-MiniLM quality is insufficient. |
| `fastmcp` | `mcp` SDK directly | If you need finer protocol control. FastMCP's decorator pattern is significantly less boilerplate and is now the recommended pattern per official MCP Python SDK docs (FastMCP 1.0 was incorporated into the official SDK). |
| `langchain-text-splitters` | `tree-sitter` + custom | If you need AST-level code chunking (function/class boundaries). For this use case (skill/workflow search), semantic proximity matters more than syntactic boundaries; langchain splitters are sufficient. |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| ChromaDB with Python 3.14 | GitHub issues #5643, #5983, #5996 document hnswlib compile failures and pydantic import errors on Python 3.14.x as of Feb 2026. Not yet fixed. | `sqlite-vec` (works), or pin Python to 3.13 and use ChromaDB |
| `mcp` SDK or `fastmcp` with Python 3.14 | pydantic-core Rust compilation fails on Python 3.14 ABI (GitHub issue #1451). Neither fastmcp 3.0.2 nor mcp 1.26.0 declare Python 3.14 support. | Use Pixi feature environment pinned to Python 3.13 |
| `sqlite-vss` (predecessor to sqlite-vec) | Deprecated, based on Faiss, much heavier dependency, known stability issues. sqlite-vec is the author's direct replacement and is now stable (0.1.6). | `sqlite-vec` |
| Qdrant / Weaviate / Pinecone | All require external server processes or cloud services. Violates the local-first, zero-infra constraint for personal use. | `sqlite-vec` |
| `faiss-cpu` directly | Lower-level than needed; no persistence layer; requires manual index serialization. sqlite-vec gives you persistence via SQLite for free. | `sqlite-vec` |
| Fixed chunk size without structure awareness | Splitting markdown at 512 chars without respecting headers destroys semantic coherence. Splitting code at character boundaries orphans function bodies. | `MarkdownHeaderTextSplitter` + `RecursiveCharacterTextSplitter` per language |

---

## Stack Patterns by Variant

**Embedding model choice:**
- Start with `all-MiniLM-L6-v2` (local, free, fast, 384-dim)
- Upgrade to `BAAI/bge-base-en-v1.5` (still local, 768-dim, better recall) if search quality on mixed code/prose is insufficient
- Fall back to OpenAI `text-embedding-3-small` only if local models prove inadequate — requires network and costs money but negligible at personal scale

**MCP transport:**
- Use stdio transport (default for `fastmcp.run()`) for Claude Code integration — Claude Code spawns the server as a subprocess
- The `claude mcp add` command or `fastmcp install claude-code server.py` handles registration
- Remote HTTP transport not needed for local personal use

**Chunking strategy by file type:**
- `.md` skill/workflow files: `MarkdownHeaderTextSplitter` → splits on `#`, `##`, `###` → then `RecursiveCharacterTextSplitter` on oversized chunks (>512 tokens)
- `.py` / `.ts` / `.js` files: `RecursiveCharacterTextSplitter(language="python")` or `language="js"` — respects function/class boundaries
- `.json` / `.yaml` config files: Treat as single documents if small (<2KB); otherwise split by top-level keys
- Target chunk size: 400–512 tokens, 10–15% overlap (50–75 tokens)

---

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| `sqlite-vec` 0.1.6 | Python 3.x (any), SQLite >=3.41 | Pure C extension; no Python version constraints beyond Python 3 |
| `sentence-transformers` 5.2.3 | Python 3.10–3.14, PyTorch >=2.10 | Python 3.14 works via PyTorch 2.10+ (Jan 2026); requires conda-forge `pytorch` install |
| `fastmcp` 3.0.2 | Python 3.10–3.13 only | Python 3.14 breaks pydantic-core; use Python 3.13 feature env |
| `mcp` 1.26.0 | Python 3.10–3.13 only | Same pydantic-core constraint as fastmcp |
| `langchain-text-splitters` >=0.3 | Python 3.9+ | No known Python 3.14 issues; minimal dependencies |
| `chromadb` 1.5.1 | Python 3.9–3.13 | Python 3.14 broken as of Feb 2026 (issues #5643, #5983, #5996) |

---

## Recommended Architecture Summary

```
pagex/
  indexer.py        — walk dirs, chunk files, call sentence-transformers, store in sqlite-vec
  searcher.py       — query sqlite-vec, return ranked results with metadata
  mcp_server.py     — fastmcp server exposing search as @mcp.tool (Python 3.13 env)
  cli.py            — click CLI calling searcher.py (pagex search "...")
  index.db          — sqlite database with vec0 virtual table (local, single file)
```

The MCP server (`mcp_server.py`) and indexer/CLI (`indexer.py`, `cli.py`) can share the same `index.db` SQLite file — sqlite-vec has no concurrency restrictions for read-heavy workloads typical of search.

---

## Sources

- Context7 `/asg017/sqlite-vec` — KNN query patterns, vec0 virtual table, Python serialization
- Context7 `/modelcontextprotocol/python-sdk` — FastMCP decorator pattern, stdio transport configuration
- Context7 `/chroma-core/chroma` — Chroma API and hybrid search (for alternatives analysis)
- Context7 `/huggingface/sentence-transformers` — all-MiniLM encoding patterns, semantic search
- [sqlite-vec PyPI](https://pypi.org/project/sqlite-vec/) — version 0.1.6 stable, 0.1.7a10 pre-release (Feb 2026) — HIGH confidence
- [fastmcp PyPI](https://pypi.org/project/fastmcp/) — version 3.0.2, Python 3.10–3.13 — HIGH confidence
- [mcp PyPI](https://pypi.org/project/mcp/) — version 1.26.0, Python 3.10–3.13 — HIGH confidence
- [sentence-transformers PyPI](https://pypi.org/project/sentence-transformers/) — version 5.2.3, Python 3.10–3.13 — HIGH confidence
- [chromadb PyPI](https://pypi.org/project/chromadb/) — version 1.5.1 — HIGH confidence
- [GitHub issue: MCP SDK Python 3.14 build failure](https://github.com/modelcontextprotocol/python-sdk/issues/1451) — pydantic-core Rust failure — HIGH confidence
- [GitHub issue: ChromaDB Python 3.14 failure](https://github.com/chroma-core/chroma/issues/5643) — hnswlib compile error — HIGH confidence
- [PyTorch Python 3.14 support](https://github.com/pytorch/pytorch/issues/156856) — PyTorch 2.10.0 adds Python 3.14 support — HIGH confidence
- [FastMCP + Claude Code integration](https://gofastmcp.com/integrations/claude-code) — `claude mcp add` command pattern — MEDIUM confidence (official FastMCP docs)
- [Best chunking strategies for RAG 2025](https://www.firecrawl.dev/blog/best-chunking-strategies-rag-2025) — 400–512 tokens, 10–20% overlap — MEDIUM confidence (multiple sources agree)
- [ChromaDB vs sqlite-vec comparison](https://stephencollins.tech/posts/sqlite-vs-chroma-comparative-analysis) — DX comparison — LOW confidence (single blog post, used for alternatives analysis only)

---

*Stack research for: PageX vector/RAG + MCP layer*
*Researched: 2026-02-23*
