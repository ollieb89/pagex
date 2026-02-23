# Phase 1: Foundation + Indexing Pipeline - Context

**Gathered:** 2026-02-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the foundational infrastructure for PageX: Pixi environment, `pagex.yaml` config schema, sqlite-vec store, embedder abstraction, file-type-aware chunker, and the `pagex index` CLI command with incremental update and stale chunk cleanup. Search, query, and MCP are separate phases.

</domain>

<decisions>
## Implementation Decisions

### Config schema
- Named sources: `sources:` is a dict with names as keys (e.g., `my-skills:`) — names used for `--source` filtering in search
- Config resolution: local `pagex.yaml` first, then `~/.pagex/pagex.yaml` fallback (project-local takes precedence)
- Top-level `model:` key separate from `sources:` — changing the model is a one-liner, not buried per-source
- Global `default_types:` list (e.g., `.md, .py, .ts, .js, .json, .yaml`), per-source `types:` overrides the global default
- Global `exclude:` list with sensible defaults (e.g., `node_modules`, `.git`, `__pycache__`, `dist`, `.venv`)
- DB path always at `~/.pagex/pagex.db` — not configurable, global store

### Chunking strategy
- **Markdown** (`.md`): split at `##` headings — each section = one chunk with its heading as context
- **Python / TypeScript / JavaScript** (`.py`, `.ts`, `.js`): split at function/class boundaries (AST-aware or regex fallback)
- **JSON / YAML** (`.json`, `.yaml`): whole file as one chunk — keys are semantically interdependent
- **Max chunk size cap**: if a section or function exceeds ~512 tokens, split further with overlap to protect embedding quality

### Embedding model default
- Default model: `sentence-transformers/all-MiniLM-L6-v2` — local, no API key, works offline, 22MB
- Both sentence-transformers and OpenAI (`text-embedding-3-small`) supported in Phase 1 via embedder abstraction
- `pagex index --full`: clears all existing chunks and reindexes from scratch with current model (no mixed-model state)
- Auto-detect model mismatch: if config model ≠ stored model, print warning and exit — user must run `pagex index --full` explicitly

### Indexing UX
- **Full run**: rich progress bar showing current source and file (`Scanning... [=====>  ] 47/120 files | my-skills | skill-name.md`)
- **Incremental, no changes**: brief summary only (`Already up to date. 120 files, 347 chunks. (0.3s)`)
- **Incremental, changes**: compact diff summary (`Indexed 3 new, updated 1, removed 2 — 347 chunks total. (1.2s)`)
- `--verbose` flag available for per-file detail lines; compact summary is the default

### Claude's Discretion
- Exact progress bar library/implementation
- Precise regex patterns for function/class boundary detection
- Overlap token count for max-chunk-size splits
- Error message wording
- Exact default `exclude` list entries

</decisions>

<specifics>
## Specific Ideas

- No specific references — open to standard approaches for the implementation

</specifics>

<deferred>
## Deferred Ideas

- None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-foundation-indexing-pipeline*
*Context gathered: 2026-02-23*
