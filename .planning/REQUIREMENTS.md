# Requirements: PageX — Agent Library Indexer

**Defined:** 2026-02-23
**Core Value:** Finding the right existing agent file, pattern, or skill in seconds — so you build on what you have instead of reinventing it.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Configuration

- [ ] **CONF-01**: User can configure source directories to index via `pagex.yaml`
- [ ] **CONF-02**: User can set embedding model in config (local vs OpenAI)
- [ ] **CONF-03**: User can configure file type inclusion/exclusion patterns
- [ ] **CONF-04**: Config supports named sources (e.g., "my-skills", "cloned-repos")

### Ingestion

- [ ] **INGEST-01**: User can run `pagex index` to index all configured sources
- [ ] **INGEST-02**: Indexer supports .md, .py, .ts, .js, .json, .yaml file types
- [ ] **INGEST-03**: Indexer uses structure-aware chunking (markdown headers for .md; language-aware splitting for .py/.ts)
- [ ] **INGEST-04**: Each chunk has deterministic content-hash-based ID (no duplicates on re-index)
- [ ] **INGEST-05**: Incremental indexing only re-embeds files whose content has changed (mtime + sha256)
- [ ] **INGEST-06**: Index stores per-chunk metadata: file path, line range, file type, source name, content hash, embedding model version, last-indexed timestamp
- [ ] **INGEST-07**: Re-index removes stale chunks for deleted/moved files (no ghost documents)

### Search

- [ ] **SEARCH-01**: User can search with a natural language query and get ranked results
- [ ] **SEARCH-02**: Search uses hybrid ranking: vector similarity (sqlite-vec) + keyword (SQLite FTS5)
- [ ] **SEARCH-03**: User can filter results by source directory
- [ ] **SEARCH-04**: User can filter results by file type (.md, .py, etc.)
- [ ] **SEARCH-05**: Result format is configurable: snippets (CLI), full content (MCP), structured metadata (API)

### Classification

- [ ] **CLASS-01**: Indexer classifies agent files by construct type: skill, prompt, workflow, agent config, code, documentation
- [ ] **CLASS-02**: Classification is stored as metadata per chunk and filterable at query time
- [ ] **CLASS-03**: User can search by construct type (e.g., "show me workflow files matching X")

### AI Summaries

- [ ] **SUMM-01**: Indexer generates an AI summary for each indexed file at index time
- [ ] **SUMM-02**: Summaries are indexed alongside raw text to improve retrieval on short/poorly-named files
- [ ] **SUMM-03**: Summary generation uses the existing `pageindex/` LLM pipeline where applicable

### CLI

- [ ] **CLI-01**: `pagex index` indexes all configured sources
- [ ] **CLI-02**: `pagex search "<query>"` returns ranked results with file path, snippet, and relevance score
- [ ] **CLI-03**: `pagex search` supports `--source`, `--type`, `--limit` flags
- [ ] **CLI-04**: `pagex status` shows index stats (file count, chunk count, last indexed)

### MCP Server

- [ ] **MCP-01**: PageX exposes a FastMCP server registerable with Claude Code via stdio transport
- [ ] **MCP-02**: MCP `search` tool returns full file content for top matches
- [ ] **MCP-03**: MCP `search` tool accepts query, optional source filter, optional type filter
- [ ] **MCP-04**: MCP server never writes to stdout (all logging goes to stderr)
- [ ] **MCP-05**: MCP tool schemas use top-level `type: "object"` (no Union types) for Claude Code compatibility

### Python API

- [ ] **API-01**: `from pagex import search` returns structured results: path, type, construct_type, summary, score, snippet
- [ ] **API-02**: `from pagex import index` triggers incremental re-index programmatically
- [ ] **API-03**: API result format is consistent with MCP and CLI (same underlying query engine)

## v2 Requirements

Deferred to future release.

### Enrichment

- **ENRICH-01**: Agent-file relationship mapping (which agents use which skills)
- **ENRICH-02**: Usage frequency tracking (which files you've retrieved most)
- **ENRICH-03**: Automatic tagging from file frontmatter / YAML headers

### Integrations

- **INT-01**: OpenClaw channel plugin integration (query index from within OpenClaw)
- **INT-02**: GitHub Actions indexer (auto-index on push to agent repos)

## Out of Scope

| Feature | Reason |
|---------|--------|
| File watching / auto-reindex | Daemon complexity; manual re-index is sufficient |
| Web UI | CLI + MCP covers all use cases; no new capabilities |
| Cloud sync / multi-machine index | Local-first; adds auth/sync complexity for v1 |
| AST parsing for all languages | High complexity; agent files are mostly .md/.yaml where AST is irrelevant |
| Real-time search-as-you-type | Overkill for CLI/MCP use case |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| CONF-01 | Phase 1 | Pending |
| CONF-02 | Phase 1 | Pending |
| CONF-03 | Phase 1 | Pending |
| CONF-04 | Phase 1 | Pending |
| INGEST-01 | Phase 1 | Pending |
| INGEST-02 | Phase 1 | Pending |
| INGEST-03 | Phase 1 | Pending |
| INGEST-04 | Phase 1 | Pending |
| INGEST-05 | Phase 1 | Pending |
| INGEST-06 | Phase 1 | Pending |
| INGEST-07 | Phase 1 | Pending |
| SEARCH-01 | Phase 2 | Pending |
| SEARCH-02 | Phase 2 | Pending |
| SEARCH-03 | Phase 2 | Pending |
| SEARCH-04 | Phase 2 | Pending |
| SEARCH-05 | Phase 2 | Pending |
| CLI-01 | Phase 2 | Pending |
| CLI-02 | Phase 2 | Pending |
| CLI-03 | Phase 2 | Pending |
| CLI-04 | Phase 2 | Pending |
| MCP-01 | Phase 3 | Pending |
| MCP-02 | Phase 3 | Pending |
| MCP-03 | Phase 3 | Pending |
| MCP-04 | Phase 3 | Pending |
| MCP-05 | Phase 3 | Pending |
| API-01 | Phase 3 | Pending |
| API-02 | Phase 3 | Pending |
| API-03 | Phase 3 | Pending |
| CLASS-01 | Phase 4 | Pending |
| CLASS-02 | Phase 4 | Pending |
| CLASS-03 | Phase 4 | Pending |
| SUMM-01 | Phase 4 | Pending |
| SUMM-02 | Phase 4 | Pending |
| SUMM-03 | Phase 4 | Pending |

**Coverage:**
- v1 requirements: 34 total
- Mapped to phases: 34
- Unmapped: 0

---
*Requirements defined: 2026-02-23*
*Last updated: 2026-02-23 after roadmap creation*
