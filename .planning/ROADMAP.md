# Roadmap: PageX — Agent Library Indexer

## Overview

PageX is built bottom-up: the indexing foundation must be correct before any query surface is layered on top. Chunking strategy, deduplication, and model version tracking are established in Phase 1 because retrofitting them requires a full reindex — the most expensive mistake in a vector search system. Phase 2 builds the shared query engine and CLI on top of the indexed data. Phase 3 wires the MCP server and Python API as thin adapters over the already-proven query engine. Phase 4 adds classification metadata and AI summaries as enrichment, after the core pipeline is validated with real query patterns.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation + Indexing Pipeline** - Pixi environment, config schema, sqlite-vec store, chunker, embedder, and incremental `pagex index` command
- [ ] **Phase 2: Query Engine + CLI** - Shared query core with hybrid vector+keyword search, CLI commands (`pagex search`, `pagex status`)
- [ ] **Phase 3: MCP Server + Python API** - FastMCP server registered with Claude Code, Python `pagex.search` / `pagex.index` API
- [ ] **Phase 4: Classification + AI Summaries** - Construct-type metadata (skill/prompt/workflow), filterable search, AI-generated per-file summaries via existing pageindex pipeline

## Phase Details

### Phase 1: Foundation + Indexing Pipeline
**Goal**: Users can reliably index their agent file libraries with correct chunking, deduplication, and incremental update behavior
**Depends on**: Nothing (first phase)
**Requirements**: CONF-01, CONF-02, CONF-03, CONF-04, INGEST-01, INGEST-02, INGEST-03, INGEST-04, INGEST-05, INGEST-06, INGEST-07
**Success Criteria** (what must be TRUE):
  1. User can run `pagex index` against a directory of agent files and find all .md, .py, .ts, .js, .json, .yaml files indexed into the local sqlite-vec database
  2. Running `pagex index` a second time without file changes produces the same document count (no duplicates)
  3. Deleting a file and running `pagex index` removes that file's chunks from the index (no ghost documents)
  4. User can configure which directories and file types to index via `pagex.yaml`, with named source support
  5. Changing the embedding model in config and running `pagex index --full` produces a clean reindex with the new model (no stale vectors from mismatched model)
**Plans**: TBD

Plans:
- [ ] 01-01: Pixi environment setup, config schema (`pagex.yaml`), and typed `Config` dataclass
- [ ] 01-02: sqlite-vec store (`store.py`), schema design, and embedder abstraction (sentence-transformers + OpenAI)
- [ ] 01-03: Scanner, change detector (mtime + sha256), and file-type-aware chunker
- [ ] 01-04: Indexer orchestration (`pagex index` command) with incremental update and stale chunk cleanup

### Phase 2: Query Engine + CLI
**Goal**: Users can search their indexed agent library with natural language queries and get ranked, filterable results from the terminal
**Depends on**: Phase 1
**Requirements**: SEARCH-01, SEARCH-02, SEARCH-03, SEARCH-04, SEARCH-05, CLI-01, CLI-02, CLI-03, CLI-04
**Success Criteria** (what must be TRUE):
  1. User can run `pagex search "tool that retries HTTP requests"` and get ranked results showing file path, line range, snippet, and relevance score
  2. Searching for a known function name (e.g., `pagex search "retry_request"`) returns results — hybrid keyword ranking catches exact identifier matches that pure vector search misses
  3. User can filter results with `--source my-skills --type .py --limit 5` flags and get only matching files
  4. User can run `pagex status` and see total file count, chunk count, embedding model, and last indexed timestamp
**Plans**: TBD

Plans:
- [ ] 02-01: Shared `query_engine.py` with sqlite-vec KNN + SQLite FTS5 hybrid ranking
- [ ] 02-02: CLI commands (`pagex search`, `pagex status`) as format adapters over query engine

### Phase 3: MCP Server + Python API
**Goal**: Claude Code can search the agent library via MCP tools, and Python scripts can query it programmatically — both using the same query engine as the CLI
**Depends on**: Phase 2
**Requirements**: MCP-01, MCP-02, MCP-03, MCP-04, MCP-05, API-01, API-02, API-03
**Success Criteria** (what must be TRUE):
  1. Claude Code can call `pagex_search` with a natural language query and receive full file content for top matches — registered via `claude mcp add` and working in an active session
  2. The MCP server produces no stdout output during normal operation — all logging goes to stderr, preserving the JSON-RPC stdio channel
  3. MCP tool schemas are accepted by Claude Code without schema validation errors (no Union types, top-level `type: "object"`)
  4. `from pagex import search` returns structured results (path, type, construct_type, summary, score, snippet) using the same ranking as CLI search
**Plans**: TBD

Plans:
- [ ] 03-01: FastMCP server (`mcp_server.py`) with `pagex_search` and `pagex_get_file` tools, stdio transport, stderr-only logging
- [ ] 03-02: Python API (`pagex/__init__.py` exports: `search`, `index`) and end-to-end Claude Code integration test

### Phase 4: Classification + AI Summaries
**Goal**: Users can filter searches by agent construct type (skill, prompt, workflow, agent config, code, documentation) and get improved recall on sparse files via AI-generated summaries
**Depends on**: Phase 3
**Requirements**: CLASS-01, CLASS-02, CLASS-03, SUMM-01, SUMM-02, SUMM-03
**Success Criteria** (what must be TRUE):
  1. User can run `pagex search "HTTP retry" --construct-type skill` and get only files classified as skills, with classification stored as filterable metadata per chunk
  2. Running `pagex index` on a directory of short or poorly-named files produces AI summaries indexed alongside raw text — a query for the file's intent (not its filename) returns the file in results
  3. AI summary generation is opt-in via config and uses the existing `pageindex/` LLM pipeline where applicable (not a reimplementation)
**Plans**: TBD

Plans:
- [ ] 04-01: Construct-type classifier integrated into indexing pipeline, classification metadata stored and filterable
- [ ] 04-02: AI summary generation via `pageindex/` pipeline integration, summaries indexed alongside chunk text

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation + Indexing Pipeline | 0/4 | Not started | - |
| 2. Query Engine + CLI | 0/2 | Not started | - |
| 3. MCP Server + Python API | 0/2 | Not started | - |
| 4. Classification + AI Summaries | 0/2 | Not started | - |
