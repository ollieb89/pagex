# Project Research Summary

**Project:** PageX — Vector RAG Indexer + MCP Server for Agent File Libraries
**Domain:** Local-first semantic search / RAG pipeline for AI agent file libraries, exposed via CLI and MCP
**Researched:** 2026-02-23
**Confidence:** HIGH (stack constraints verified via GitHub issues; architecture and pitfalls verified via official docs)

## Executive Summary

PageX is a local-first semantic search layer over AI agent file libraries (skills, prompts, workflows, configs). The established pattern for this class of tool is a three-layer architecture: an indexing pipeline that embeds file chunks into a vector store, a shared query engine that all access surfaces call, and access adapters (CLI, MCP, Python API). The critical build constraint is that the existing codebase runs Python 3.14 via Pixi/conda-forge, but the MCP SDK (`fastmcp`, `mcp`) and ChromaDB are both broken on Python 3.14 as of February 2026. The recommended resolution is a Pixi feature environment pinned to Python 3.13 for the MCP and vector layer, keeping Python 3.14 for the existing `pageindex/` pipeline.

The recommended stack is `sqlite-vec` for vector storage (zero infrastructure — a single `.db` file), `sentence-transformers` with `all-MiniLM-L6-v2` for local free embeddings, and `fastmcp` for the MCP server. This combination satisfies the project's local-first, zero-infrastructure constraint and avoids every broken alternative. The key architectural principle is a single shared `query_engine.py` that CLI, MCP, and the Python API all call — preventing query logic from diverging across access surfaces. All three access surfaces are format adapters only.

The most critical risks are foundational: wrong chunking strategy (hard/expensive to fix post-indexing), missing deduplication on re-index (creates silent duplicate results), and `print()` in the MCP server breaking the stdio JSON-RPC protocol. All three must be addressed in Phase 1 before any content is indexed. The good news is that all risks are well-understood and have clear prevention strategies; none require novel solutions. The project is building on established RAG + MCP patterns with solid reference implementations to draw from.

## Key Findings

### Recommended Stack

The project's local-first constraint rules out ChromaDB (Python 3.14 broken), Qdrant/Weaviate (require server processes), and pgvector (requires PostgreSQL). `sqlite-vec` is the correct choice: pure C extension, loads into any SQLite database, zero infrastructure, and fully functional on Python 3.14. Embeddings use `sentence-transformers` with `all-MiniLM-L6-v2` (22M params, 384-dim, 5–14k sentences/sec on CPU). The MCP layer uses `fastmcp` 3.0.2 in a Pixi feature environment pinned to Python 3.13.

See [STACK.md](.planning/research/STACK.md) for full version compatibility matrix and installation instructions.

**Core technologies:**
- `sqlite-vec` 0.1.6 — vector storage + KNN search — zero infrastructure, single `.db` file, pure C extension with no Python version constraints
- `sentence-transformers` 5.2.3 — local embedding generation — free, offline, no API cost; PyTorch 2.10 added Python 3.14 support, making this the only fully viable local embedding option
- `fastmcp` 3.0.2 — MCP server for Claude Code integration — canonical Python-first MCP framework; requires Python 3.13 feature env due to pydantic-core Rust build failure on 3.14
- `langchain-text-splitters` — structured chunking — `MarkdownHeaderTextSplitter` for `.md`, `RecursiveCharacterTextSplitter(language=...)` for code; avoids hand-rolling splitting logic

**Critical version constraint:** `fastmcp` and `mcp` SDK are broken on Python 3.14. Use Pixi feature environments: `[feature.vector]` with `python = "3.13.*"`. The existing pageindex pipeline remains on Python 3.14.

### Expected Features

All research sources converge: hybrid search (semantic + keyword) is table stakes for developer query patterns, not a differentiator. Pure semantic search fails on exact identifiers (`useEffect`, function names, error codes). BM25 keyword boost alongside vector search is standard in every mature tool in this space.

See [FEATURES.md](.planning/research/FEATURES.md) for full prioritization matrix and competitor analysis.

**Must have (v1 — table stakes):**
- Hybrid search (semantic + BM25 keyword) — pure vector alone fails on code identifiers
- File ingestion pipeline — `.md`, `.py`, `.ts`, `.js`, `.json`, `.yaml` with ignore patterns
- Incremental re-index command (`pagex index`) — manual trigger, not file watching
- CLI query interface (`pagex search "..."`) — terminal-first developer workflow
- MCP server with `pagex_search` and `pagex_get_file` tools — Claude Code integration is a core requirement
- Result snippets with file path and line numbers — essential for developer usability
- Configurable source paths — multi-repo indexing across arbitrary directories
- `.gitignore`-aware ignore patterns — exclude `node_modules`, `__pycache__`, `dist/`

**Should have (v1.x — after validation):**
- File-type classification metadata — `skill`, `prompt`, `workflow`, `agent config`, `code` tags for filtered search
- AI-generated per-file summaries — leverages existing `pageindex/` LLM pipeline; opt-in due to cost
- LLM call cost tracking — differentiator; explicit cost awareness per index run

**Defer (v2+):**
- Agent-file-aware chunking — high value, high complexity; only justified if generic chunking fails in practice
- Cross-repo deduplication — useful when index grows large; premature at launch scale
- Query expansion / synonym handling — good embeddings handle most cases; re-evaluate with evidence

**Anti-features to avoid:**
- File watching / auto-reindex — daemon complexity, race conditions; explicitly out of scope for v1
- Web UI — zero additional use case for the target user (solo dev using CLI + Claude Code)
- Cloud sync — auth/privacy overhead; out of scope for v1

### Architecture Approach

The system has four clear layers: Configuration (typed `Config` object loaded from `pagex.yaml`), Indexing Pipeline (scanner → change detector → chunker → embedder → store), Query Engine (shared core called by all access surfaces), and Access Layer (CLI, MCP server, Python API as thin format adapters). The key constraint is that `store.py` is the single DB gateway — neither MCP server nor query engine touch the DB directly.

See [ARCHITECTURE.md](.planning/research/ARCHITECTURE.md) for full component diagram, data flow, and code patterns.

**Major components:**
1. `config.py` — typed Config dataclass; all components receive a Config object, none read files/env vars themselves
2. `indexer.py` — orchestrates scan → diff → chunk → embed → store; only write path to the DB
3. `scanner.py` + `change_detector.py` — mtime + content hash two-level change detection; skip re-embedding unchanged files
4. `chunker.py` — file-type-aware splitting: header-aware for `.md`, function-boundary for `.py/.ts/.js`, key-level for `.yaml/.json`
5. `embedder.py` — embedding abstraction (local sentence-transformers or OpenAI); model once at startup
6. `store.py` — single DB gateway; owns the sqlite-vec schema; indexer and query engine both go through here
7. `query_engine.py` — shared query core: embed query → vector search → rank → return; never contains format logic
8. `mcp_server.py` — thin FastMCP adapter; calls query_engine only; all debug output to stderr, never stdout
9. `pagex_cli.py` — CLI format adapter; calls indexer and query_engine

**Build order:** config → store → embedder → scanner → change_detector → chunker → indexer → query_engine → (CLI, MCP, API in parallel)

### Critical Pitfalls

See [PITFALLS.md](.planning/research/PITFALLS.md) for full details including recovery strategies and a "looks done but isn't" checklist.

1. **Embedding model version lock-in** — Store `embedding_model` and version as metadata on every vector from day one. On startup, check stored model matches configured model; refuse to query on mismatch. Design `pagex index --full` as a first-class Phase 1 command, not an afterthought.

2. **stdout corruption in MCP stdio transport** — Configure all logging to `sys.stderr` before any other code runs in `mcp_server.py`. Never use `print()` in the MCP server. Suppress third-party library startup output (sentence-transformers model loading). Verify with `mcp dev` before connecting to Claude Code.

3. **Wrong chunking strategy requiring full reindex** — Define file-type-specific chunkers before embedding any content. Changing chunking strategy post-index requires dropping all vectors and re-embedding everything. This is a data migration, not a bug fix.

4. **Duplicate embeddings on re-index** — Use deterministic document IDs (`hash(absolute_path + content_hash)`). Use `upsert` semantics throughout. Verify by running `pagex index` twice and asserting document count is unchanged.

5. **Ghost documents (deleted files remaining in index)** — The cleanup pass (diff DB state vs filesystem, delete removed entries) must be part of the core re-index loop from Phase 1, not deferred. Without it, stale paths accumulate and return `FileNotFoundError` in the MCP tool.

6. **MCP tool schema rejection by Claude Code** — Keep all tool parameters as simple scalars (`str`, `int`, `bool`). Avoid `Union`, `Optional` with complex types. Always top-level `type: "object"`. Test against Claude Code directly — `mcp dev` uses a different validator.

## Implications for Roadmap

Research strongly supports a bottom-up build order: foundation before query before access surfaces. The architecture file explicitly defines phase boundaries and the pitfalls file maps each critical pitfall to its prevention phase. The roadmap should follow this sequencing.

### Phase 1: Foundation and Indexing Pipeline

**Rationale:** Every other feature depends on files actually being indexed correctly. The chunking strategy, deduplication scheme, model versioning, and cleanup logic must all be established here — they cannot be retrofitted without a full reindex. This is the highest-risk phase because mistakes here are expensive to undo.

**Delivers:** Working `pagex index` command that correctly indexes, incrementally updates, and cleans up deleted files across configured source directories.

**Addresses (from FEATURES.md):** File ingestion pipeline, incremental re-index command, configurable source paths, ignore patterns.

**Avoids (from PITFALLS.md):** Wrong chunking strategy, duplicate embeddings, ghost documents, missing model version tracking, missing ignore patterns.

**Stack:** sqlite-vec (vec0 virtual table), sentence-transformers (loaded once at startup, batch_size=64), langchain-text-splitters (per file type), Pixi Python 3.13 feature env.

**Research flag:** Standard patterns — well-documented incremental indexing and chunking patterns exist. No additional research phase needed.

### Phase 2: Query Engine and CLI

**Rationale:** Once files are indexed, the query surface can be built on top. The shared `query_engine.py` must be established here, before the MCP server, so MCP is built as a thin adapter from the start rather than duplicating query logic.

**Delivers:** Working `pagex search "query"` CLI command returning ranked results with file paths, snippets, and scores.

**Addresses (from FEATURES.md):** Semantic search, hybrid search (vector + BM25/FTS5 keyword), result snippets with line numbers, relevance scoring.

**Avoids (from PITFALLS.md):** Separate query logic per access surface (the query core is established here and never duplicated), returning raw similarity scores without context.

**Architecture:** `query_engine.py` as the shared core; `pagex_cli.py` as first format adapter. Hybrid search requires adding SQLite FTS5 table alongside the sqlite-vec table (sqlite-vec does not bundle keyword search).

**Research flag:** May need targeted research on sqlite-vec + FTS5 hybrid search join pattern — this specific combination is less documented than ChromaDB/LanceDB native hybrid. Consider `/gsd:research-phase` during planning.

### Phase 3: MCP Server and Claude Code Integration

**Rationale:** MCP server is a thin adapter over the already-built query engine. Build it after the query engine is proven so MCP implementation complexity does not contaminate query logic design.

**Delivers:** Working MCP server registered with Claude Code, exposing `pagex_search` and `pagex_get_file` tools. Full Claude Code integration validated end-to-end.

**Addresses (from FEATURES.md):** MCP server with search and file retrieval tools.

**Avoids (from PITFALLS.md):** stdout corruption (logging infrastructure established first), MCP tool schema Union type rejection (simple scalar types throughout), large file MCP output limit (snippet + path pattern, `get_file` for full content), tool name collision (prefix all tools with `pagex_`).

**Stack:** fastmcp 3.0.2, Python 3.13 Pixi feature env, stdio transport, `.mcp.json` project-scoped registration.

**Research flag:** Standard patterns — FastMCP + Claude Code integration is well-documented. No additional research phase needed.

### Phase 4: Enrichment and Classification (v1.x)

**Rationale:** Add after v1 is validated with real query patterns. File-type classification enables filtered search; AI-generated summaries improve recall on short/sparse files. Both depend on the Phase 1 indexing pipeline being stable.

**Delivers:** Filterable search by file type (`--type prompt`, `--type skill`), improved recall via LLM-generated summaries, LLM cost tracking per index run.

**Addresses (from FEATURES.md):** File-type classification metadata, AI-generated per-file summaries, LLM call cost tracking.

**Avoids (from PITFALLS.md):** Premature LLM cost without opt-in gate; avoid overwriting clean chunks with low-quality summaries for non-prose files.

**Research flag:** AI-generated summaries using the existing `pageindex/` pipeline — the integration boundary with `pageindex/page_index_md.py` needs validation. Consider `/gsd:research-phase` to understand what the existing LLM pipeline produces and how to reuse it cleanly.

### Phase Ordering Rationale

- The architecture file's build order (config → store → embedder → scanner → change_detector → chunker → indexer → query_engine → access surfaces) directly maps to the four phases above.
- Pitfalls 1 (model lock-in), 3 (chunking), 4 (deduplication), and 5 (ghost documents) all specify "Phase 1 (index pipeline)" as the prevention phase. This confirms that Phase 1 carries the highest risk and must be treated as a foundation, not a draft.
- Hybrid search (sqlite-vec + FTS5) must be designed before the first production index run because adding a keyword index to an existing vector DB may require schema migration.
- MCP is deliberately Phase 3 (not Phase 2) to ensure it is built as a thin adapter, not as a first-class query implementation that later gets retrofitted.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2 (Query Engine):** sqlite-vec + SQLite FTS5 hybrid search join pattern is less documented than ChromaDB/LanceDB equivalents. Need to validate the specific SQL pattern for combining cosine similarity ranking with BM25 scores in a single query.
- **Phase 4 (Enrichment):** Integration with existing `pageindex/page_index_md.py` LLM pipeline — need to understand output format and reuse boundary before designing the enrichment pass.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** Incremental indexing with mtime + content hash is a documented pattern; chunking with langchain-text-splitters is well-understood.
- **Phase 3 (MCP Server):** FastMCP + Claude Code via stdio is well-documented in official FastMCP and MCP SDK docs.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Python 3.14 compatibility issues verified via GitHub issue tracker (direct evidence). sqlite-vec, sentence-transformers, fastmcp versions verified via PyPI and official docs. |
| Features | HIGH | Multiple converging sources: Cursor, Sourcegraph, VectorCode, mcp-local-rag, Azure RAG guide. Hybrid search as table stakes is consensus across all sources. |
| Architecture | HIGH | MCP protocol patterns from official Anthropic docs + Context7. Incremental indexing patterns from multiple production implementations. Component decomposition is standard for this class of tool. |
| Pitfalls | HIGH | MCP schema and stdio pitfalls from official Claude Code GitHub issues. Embedding model mismatch from ChromaDB official docs + multiple community post-mortems. Chunking pitfalls from 2026 RAG benchmarks. |

**Overall confidence:** HIGH

### Gaps to Address

- **sqlite-vec + FTS5 hybrid search:** The exact SQL for combining vector similarity and full-text search scores in a single ranked result set needs validation. sqlite-vec's KNN query returns distances; FTS5 returns BM25 scores; merging these into a combined ranking is not covered in sqlite-vec docs. Validate during Phase 2 planning with a small prototype.
- **sentence-transformers batch size on target hardware:** PITFALLS.md flags batch size as critical for performance. The optimal value (64–128 typically) should be benchmarked on the actual target machine before committing to a default config value.
- **pageindex/ integration boundary:** The existing `pageindex/page_index_md.py` LLM pipeline produces structured tree output from Markdown and PDFs. The exact output format and reuse pattern for Phase 4 enrichment is not researched. Defer until Phase 4 planning.
- **Model download on first run:** `all-MiniLM-L6-v2` requires ~80MB model download on first use. The UX for first-run initialization (progress display, storage location) is not designed. Address during Phase 1 implementation planning.

## Sources

### Primary (HIGH confidence)
- `sqlite-vec` GitHub (asg017/sqlite-vec) via Context7 — KNN query patterns, vec0 virtual table, Python serialization
- `modelcontextprotocol/python-sdk` via Context7 — FastMCP decorator pattern, stdio transport, tool schema requirements
- `huggingface/sentence-transformers` via Context7 — encoding patterns, batch sizing, semantic search
- [sqlite-vec PyPI](https://pypi.org/project/sqlite-vec/) — version 0.1.6 stable, 0.1.7a10 pre-release
- [fastmcp PyPI](https://pypi.org/project/fastmcp/) — version 3.0.2, Python 3.10–3.13
- [mcp PyPI](https://pypi.org/project/mcp/) — version 1.26.0, Python 3.10–3.13
- [GitHub issue #1451: MCP SDK Python 3.14 build failure](https://github.com/modelcontextprotocol/python-sdk/issues/1451) — pydantic-core Rust failure confirmed
- [GitHub issue #5643: ChromaDB Python 3.14 failure](https://github.com/chroma-core/chroma/issues/5643) — hnswlib compile error confirmed
- [GitHub issue #10031: MCP outputSchema type field](https://github.com/anthropics/claude-code/issues/10031) — schema validation in Claude Code
- [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp) — official Anthropic docs
- [MCP Build Server Official Docs](https://modelcontextprotocol.io/docs/develop/build-server) — official MCP docs
- [ChromaDB FAQ: dimension mismatch](https://cookbook.chromadb.dev/faq/) — official ChromaDB docs
- [Azure RAG Architecture Guide](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-enrichment-phase) — updated 2026-02-10

### Secondary (MEDIUM confidence)
- [VectorCode MCP Deep Dive — skywork.ai](https://skywork.ai/skypage/en/VectorCode-MCP-Server-A-Deep-Dive-for-AI-Engineers/1972833164853309440) — competitor feature analysis
- [CodeGrok MCP — HackerNoon](https://hackernoon.com/codegrok-mcp-semantic-code-search-that-saves-ai-agents-10x-in-context-usage) — query expansion differentiator
- [mcp-local-rag — GitHub](https://github.com/shinpr/mcp-local-rag) — hybrid search pattern validation
- [FastMCP + Claude Code integration](https://gofastmcp.com/integrations/claude-code) — `claude mcp add` command pattern
- [Best chunking strategies for RAG 2026 — RAGaboutit](https://ragaboutit.com/the-2026-rag-performance-paradox-why-simpler-chunking-strategies-are-outperforming-complex-ai-driven-methods/) — simpler chunking benchmarks
- [Hybrid search BM25 + dense — Weaviate](https://weaviate.io/blog/hybrid-search-explained) — hybrid recall improvement data
- [sentence-transformers batch size — Medium](https://medium.com/@vici0549/it-is-crucial-to-properly-set-the-batch-size-when-using-sentence-transformers-for-embedding-models-3d41a3f8b649) — batch size guidance
- [How Cursor Indexes Your Codebase — Towards Data Science](https://towardsdatascience.com/how-cursor-actually-indexes-your-codebase/) — competitor analysis baseline

### Tertiary (LOW confidence)
- [ChromaDB vs sqlite-vec comparison — stephencollins.tech](https://stephencollins.tech/posts/sqlite-vs-chroma-comparative-analysis) — DX comparison; single blog post, used for alternatives analysis only

---
*Research completed: 2026-02-23*
*Ready for roadmap: yes*
