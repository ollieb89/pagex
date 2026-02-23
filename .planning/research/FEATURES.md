# Feature Research

**Domain:** Personal developer semantic search / RAG file indexer for AI agent libraries
**Researched:** 2026-02-23
**Confidence:** HIGH (multiple converging sources: Cursor docs, Sourcegraph docs, active MCP servers, Azure RAG architecture guide)

---

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Semantic (vector) search | Core value proposition — finding files by meaning, not exact keywords. Every competing tool (Cursor, VectorCode, CodeGrok, mcp-local-rag) does this. | MEDIUM | Requires embedding pipeline + vector DB. Already researched stack. |
| Hybrid search (semantic + keyword) | Pure semantic search fails on exact identifiers like `useEffect`, error codes, function names. Every mature tool (Claude Context, mcp-local-rag, Qdrant RAG MCP) combines BM25/keyword + vector. Without it, precision suffers badly on developer queries. | MEDIUM | Keyword boost on top of vector similarity. BM25 for exact terms. |
| Multi-format file ingestion | Users have .md, .py, .ts, .js, .json, .yaml files. PROJECT.md explicitly lists these. Tools that don't cover the user's actual file types are immediately broken. | LOW | Parsers per type; most are plain text. YAML/JSON need structure-aware splitting. |
| Result snippets with file path + line numbers | Developers need to know where a match lives. Returning a filename without context forces users to re-open every file. Sourcegraph, CodeGrok, Qdrant RAG MCP all surface line numbers. | LOW | Store chunk offsets during indexing. Return as part of result. |
| Configurable source paths | Users have files scattered across repos and arbitrary directories. PROJECT.md requires "multi-source ingestion: local skills/agents, cloned repos, arbitrary directories." Single fixed path is a non-starter. | LOW | Config file or CLI flag listing directories to index. |
| Manual re-index command | Index becomes stale as files change. Users need explicit control over when to re-index. PROJECT.md explicitly lists `pagex index` as a requirement. | LOW | CLI command triggers full or incremental re-index. |
| CLI query interface | Developers live in the terminal. The primary access pattern is: run a command, see results, copy a path. PROJECT.md requires CLI query with snippet results. | LOW | Standard Python CLI (argparse/click/typer). |
| MCP server exposing search tools | Claude Code integration is a core requirement in PROJECT.md. MCP is the standard protocol for AI tool integration. Without it, the tool is isolated from the user's primary workflow. | MEDIUM | Expose `search` and `get_file` MCP tools. Follow MCP spec. |
| Relevance scoring in results | Users need to judge result quality. Every search tool surfaces scores. Without scores, users can't know if a result is a strong match or a weak guess. | LOW | Cosine similarity score already computed during search. Expose it. |
| Ignore patterns (.gitignore-aware / configurable) | Developers don't want node_modules, .venv, dist/, build/ in their index. Every serious tool supports exclusion patterns. Without this, index quality degrades and indexing is slow. | LOW | Read .gitignore + allow extra exclude globs in config. |

### Differentiators (Competitive Advantage)

Features that set the product apart. Not required, but valued.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| AI-generated per-file summaries | The existing `pageindex/` core already does LLM-based structure extraction from PDFs and Markdown. Extending this to generate a one-sentence summary per indexed file enables richer search (query can match against summary, not just raw text) and better result display. No competitor in the MCP space does this at file level. | MEDIUM | LLM call per file at index time. Cache in metadata. Cost: ~$0.001/file with gpt-4o-mini. |
| Agent-file-aware chunking (skill/prompt/workflow detection) | Generic code indexers chunk by token count or AST. For agent files, semantic structure matters: a skill's `description` field, a prompt's system message, a workflow's steps. Chunking that preserves these boundaries produces far more relevant retrieval. CodeGrok does this for code symbols; PageX can do it for agent constructs. | HIGH | Heuristic + LLM-assisted detection. Builds on existing pageindex/ tree extraction. |
| File-type classification metadata | Storing whether a file is a "skill", "prompt", "workflow", "agent config", "tool schema", or "code" enables metadata filtering at query time ("find me prompts about summarization"). No general-purpose MCP tool does this for agent files. | MEDIUM | Classifier at index time (heuristic + optional LLM). Stored as filterable tag. |
| Cross-repo deduplication | Users clone many repos with overlapping content (multiple agent frameworks, copied prompts). Surfacing that file X and file Y are near-identical lets users identify canonical versions. Highly relevant for the target user: solo devs with many cloned repos. | HIGH | Content hash + embedding similarity threshold. Surfaced as a result flag, not blocking search. |
| LLM call cost tracking | Users indexing large libraries with LLM-based summarization want to know what it cost. No competitor surfaces this. Given PROJECT.md's explicit constraint "minimize unnecessary OpenAI calls", a cost estimate per index run differentiates PageX as cost-conscious. | LOW | Count tokens in/out per LLM call, multiply by model pricing. Report at end of index run. |
| Result reranking | Initial vector retrieval has recall but weak precision. A second-pass reranker (Cohere Rerank, or local cross-encoder) re-orders top-K results by relevance. Azure RAG guide and production tools all recommend this for quality. Moves from "technically correct" to "actually good." | MEDIUM | Optional feature, can be disabled. Adds latency (~200ms). Requires reranker API or local model. |
| Query expansion / synonym handling | Searching "authenticate" should also surface files about "verify", "login", "auth". CodeGrok explicitly notes this as a differentiator over keyword search. Agent file queries are often intent-based ("find prompt for summarizing emails") which benefits from expansion. | HIGH | LLM-generated query variants before search, or embedding-side (already handled by good embeddings). Low ROI vs complexity — consider only if retrieval quality is insufficient. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| File watching / auto-reindex on change | "Why do I have to manually re-index?" | Requires a background daemon, adds startup complexity, can thrash embeddings on rapid edits, creates race conditions between index state and query results. PROJECT.md explicitly excludes this for v1. | Manual `pagex index` command. Fast enough when run before a session. |
| Web UI / search dashboard | Visual polish, "looks professional" | Adds a full frontend build chain (HTML/CSS/JS), deployment complexity, and serves zero new use cases given the target user (solo dev using CLI + Claude Code MCP). No web UI competitor beats CLI for developer workflows anyway. | CLI + MCP covers 100% of the use case. |
| Cloud sync / shared index | "Use it on multiple machines" | Requires auth, network layer, privacy model, data residency decisions. PROJECT.md explicitly out-of-scopes this for v1. Premature for a personal tool. | Document how to copy the index file between machines manually. |
| Real-time collaborative indexing | "Share my agent library with my team" | Multi-user conflicts on a local index, auth overhead, network dependencies. Not the target user. | Out of scope; build a separate team product if validated. |
| Full AST parsing for all languages | "Better chunking for TypeScript/Python" | Extremely high implementation complexity for each language; requires maintaining multiple AST parsers. VectorCode and CodeGrok do this but it takes months to get right. For agent files, AST chunking of .md/.yaml is mostly irrelevant. | Semantic chunking by token count with paragraph-aware splitting for text files; simple function-boundary splitting for .py/.ts using regex heuristics if needed. |
| Embedding model fine-tuning | "Better results for agent-specific vocab" | Requires training data, GPU, MLOps pipeline. Massively disproportionate to the problem size. | Use `text-embedding-3-small` (OpenAI) or `nomic-ai/nomic-embed-text` (local) — both handle technical vocabulary adequately. Improve retrieval via hybrid search and reranking instead. |
| Natural language CLI interface ("search for prompts about X") | "It's more intuitive" | LLM parsing of CLI args adds latency, ambiguity, and cost to every query. Developers type precise queries; they don't need natural language parsing of the CLI itself. | Clean CLI flags (`pagex search "query" --type prompt --top 10`) are faster and more scriptable. The MCP interface is where natural language queries make sense. |

---

## Feature Dependencies

```
[Vector DB backend]
    └──required by──> [Semantic search]
                          └──required by──> [Hybrid search]
                          └──required by──> [MCP server: search tool]
                          └──required by──> [Reranking]

[File ingestion pipeline]
    └──required by──> [Index command]
    └──required by──> [Ignore patterns]
    └──required by──> [File-type classification]
    └──required by──> [AI-generated summaries]
    └──required by──> [Agent-file-aware chunking]

[Embedding model]
    └──required by──> [Semantic search]
    └──required by──> [Cross-repo deduplication]

[Relevance scoring]
    └──enhances──> [Reranking]

[File-type classification]
    └──enhances──> [Agent-file-aware chunking]
    └──enhances──> [MCP: filtered search]

[AI-generated summaries]
    └──enhances──> [Semantic search]  (summary indexed alongside raw text)
    └──required by──> [LLM call cost tracking]

[Agent-file-aware chunking] ──conflicts──> [Simple token-count chunking]
    (choose one strategy; mixing creates inconsistent chunk boundaries)
```

### Dependency Notes

- **Vector DB backend required before all search**: No search, MCP, or deduplication works without a vector store. This is the true critical path item.
- **File ingestion pipeline required before everything else**: All features above it depend on files actually getting into the index. Get this right before building query features.
- **AI-generated summaries depends on LLM calls at index time**: This has cost implications and must be opt-in or scoped to file types where summaries add value (prompts, skill descriptions — yes; raw JSON configs — no).
- **Agent-file-aware chunking conflicts with simple chunking**: Design chunking strategy once. Changing it later invalidates the entire index and requires full re-index.
- **Hybrid search depends on both vector AND keyword index**: LanceDB and ChromaDB support this natively; SQLite-vec may need a separate FTS5 table alongside the vector table.

---

## MVP Definition

### Launch With (v1)

Minimum viable product — what's needed to validate the concept.

- [ ] **File ingestion pipeline** — Ingest .md, .ts, .js, .json, .yaml, .py from configured source paths. Apply ignore patterns. Store chunks with file path, line offset, raw text, and embedding.
- [ ] **Vector DB backend** — Store and query embeddings. (Stack research determines which: sqlite-vec vs ChromaDB.)
- [ ] **Hybrid search** — Semantic + keyword search in a single query. Table stakes; pure semantic alone is insufficient for developer queries.
- [ ] **CLI query interface** — `pagex search "query"` returns top-N results with file path, snippet, and score.
- [ ] **Manual re-index command** — `pagex index` rescans all configured sources, upserts changed files, removes deleted files.
- [ ] **Configurable source paths** — Config file specifying which directories to index.
- [ ] **Ignore patterns** — Read .gitignore, plus configurable extra excludes in config.
- [ ] **MCP server** — Expose `search` tool returning file path + snippet + score. Expose `get_file_content` tool for full file retrieval. Both required for Claude Code integration.
- [ ] **Result snippets with file path and line numbers** — Every result must tell you exactly where to look.

### Add After Validation (v1.x)

Features to add once core is working and users are querying.

- [ ] **File-type classification metadata** — Add when users report wanting to filter by agent/prompt/skill/workflow. Requires seeing real query patterns first to know what classifications matter.
- [ ] **AI-generated per-file summaries** — Add when retrieval quality for short or poorly-written files is insufficient. Opt-in due to LLM cost.
- [ ] **Relevance scoring + reranking** — Add when users report "top result is wrong" consistently. Measure recall/precision first before adding complexity.
- [ ] **LLM call cost tracking** — Add alongside AI-generated summaries. Zero cost for pure-embedding index.

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] **Agent-file-aware chunking** — High value, high complexity. Only justified if generic chunking demonstrably fails for agent files. Defer until v1 search quality is measured.
- [ ] **Cross-repo deduplication** — Niche but valuable for the target user. Defer until index size grows large enough that duplicates are a real problem.
- [ ] **Query expansion / synonym handling** — Defer; good embeddings handle most synonym cases already. Re-evaluate if users report missing relevant files.

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Vector DB backend | HIGH | MEDIUM | P1 |
| File ingestion pipeline | HIGH | MEDIUM | P1 |
| Hybrid search | HIGH | MEDIUM | P1 |
| CLI query interface | HIGH | LOW | P1 |
| MCP server | HIGH | MEDIUM | P1 |
| Manual re-index command | HIGH | LOW | P1 |
| Configurable source paths | HIGH | LOW | P1 |
| Ignore patterns | HIGH | LOW | P1 |
| Result snippets + line numbers | HIGH | LOW | P1 |
| Relevance scoring | MEDIUM | LOW | P2 |
| File-type classification | MEDIUM | MEDIUM | P2 |
| AI-generated summaries | MEDIUM | MEDIUM | P2 |
| LLM cost tracking | LOW | LOW | P2 |
| Reranking | MEDIUM | MEDIUM | P2 |
| Agent-file-aware chunking | HIGH | HIGH | P3 |
| Cross-repo deduplication | MEDIUM | HIGH | P3 |
| Query expansion | LOW | HIGH | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

---

## Competitor Feature Analysis

| Feature | Cursor (codebase indexing) | VectorCode / CodeGrok (MCP) | mcp-local-rag | Our Approach |
|---------|---------------------------|------------------------------|---------------|--------------|
| Semantic search | Yes (vector embeddings, cloud-hosted via Turbopuffer) | Yes (ChromaDB / local Qdrant) | Yes (LanceDB + Transformers.js) | Yes — local-first, sqlite-vec or ChromaDB |
| Hybrid search | Yes (semantic + keyword) | CodeGrok: yes (semantic); VectorCode: semantic only | Yes (keyword boost) | Yes — required for developer query patterns |
| File type support | All code files | Code files + docs | PDF, DOCX, TXT, MD | Code + agent files: .md, .py, .ts, .js, .json, .yaml |
| MCP server | No (IDE-native, not MCP) | Yes (core feature) | Yes | Yes — required for Claude Code integration |
| Agent-file awareness | No | No (generic code only) | No | Differentiator — classify skill/prompt/workflow types |
| AI-generated summaries | No | No | No | Differentiator — leverage existing pageindex/ LLM pipeline |
| Multi-repo / multi-dir indexing | Per-project only | Per-project only | Per-collection | Yes — core requirement; index across arbitrary directories |
| Local-first | No (cloud embeddings) | Yes | Yes | Yes — no required cloud infra for v1 |
| Cost tracking | No | No | No | Differentiator — explicit LLM cost awareness |
| Snippet + line number results | Yes | CodeGrok: yes | File-level only | Yes — chunk-level results with offsets |

---

## Sources

- [How Cursor Actually Indexes Your Codebase — Towards Data Science](https://towardsdatascience.com/how-cursor-actually-indexes-your-codebase/)
- [GitHub Copilot vs Sourcegraph Cody: Which Gets Your Codebase? — Augment Code](https://www.augmentcode.com/tools/github-copilot-vs-sourcegraph-cody-which-gets-your-codebase)
- [Sourcegraph Code Search Capabilities](https://sourcegraph.com/docs/code-search/features)
- [mcp-local-rag — GitHub (shinpr)](https://github.com/shinpr/mcp-local-rag) — MEDIUM confidence (read via WebFetch)
- [claude-context — GitHub (zilliztech)](https://github.com/zilliztech/claude-context) — MEDIUM confidence
- [Qdrant RAG MCP Server — mcpservers.org](https://mcpservers.org/servers/ancoleman/qdrant-rag-mcp) — MEDIUM confidence
- [VectorCode MCP Server: A Deep Dive — skywork.ai](https://skywork.ai/skypage/en/VectorCode-MCP-Server-A-Deep-Dive-for-AI-Engineers/1972833164853309440) — MEDIUM confidence
- [CodeGrok MCP: Semantic Code Search — HackerNoon](https://hackernoon.com/codegrok-mcp-semantic-code-search-that-saves-ai-agents-10x-in-context-usage) — MEDIUM confidence
- [Develop a RAG Solution — Chunk Enrichment Phase — Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-enrichment-phase) — HIGH confidence (official Microsoft docs, updated 2026-02-10)
- [RAG indexing: Structure and evaluate for grounded LLM answers — Meilisearch](https://www.meilisearch.com/blog/rag-indexing) — MEDIUM confidence
- [Advanced RAG: Automated Structured Metadata Enrichment — Haystack](https://haystack.deepset.ai/cookbook/metadata_enrichment) — MEDIUM confidence

---
*Feature research for: Personal developer semantic search / RAG indexer for AI agent libraries*
*Researched: 2026-02-23*
