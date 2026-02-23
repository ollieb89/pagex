# Architecture Research

**Domain:** Vector RAG indexer + MCP server for agent file library
**Researched:** 2026-02-23
**Confidence:** HIGH (MCP protocol: verified via official docs + Context7; RAG pipeline patterns: verified via multiple sources)

---

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Access Layer                                  │
│                                                                       │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────────┐   │
│  │  CLI (pagex) │  │  MCP Server      │  │  Python API          │   │
│  │  query/index │  │  (stdio)         │  │  pagex.query()       │   │
│  └──────┬───────┘  └────────┬─────────┘  └──────────┬───────────┘   │
│         │                   │                        │               │
└─────────┼───────────────────┼────────────────────────┼───────────────┘
          │                   │                        │
          └───────────────────┴────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         Query Engine                                  │
│                                                                       │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │  query_engine.py                                               │   │
│  │  embed(query) → vector_search() → rank() → format_results()   │   │
│  └───────────────────────────────────────────────────────────────┘   │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
          │                                       │
          │ reads                                 │ reads
          ▼                                       ▼
┌──────────────────────────┐       ┌──────────────────────────────────┐
│  Vector Store            │       │  Index State DB (SQLite)          │
│  (sqlite-vec)            │       │                                   │
│                          │       │  files table: path, mtime,        │
│  - embeddings (BLOBs)    │       │    content_hash, indexed_at       │
│  - chunk metadata        │       │  chunks table: chunk_id, file_id, │
│  - vector similarity     │       │    content, embedding_id          │
│    search                │       │  sources table: name, path, type  │
└──────────────────────────┘       └──────────────────────────────────┘
          ▲                                       ▲
          │ written by                            │ written by
          │                                       │
┌──────────────────────────────────────────────────────────────────────┐
│                         Indexing Pipeline                             │
│                                                                       │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │  indexer.py                                                    │   │
│  │  scan_sources() → diff_files() → chunk() → embed() → store()  │   │
│  └───────────────────────────────────────────────────────────────┘   │
│                                                                       │
│  ┌──────────────────────┐    ┌────────────────────────────────────┐  │
│  │  Source Scanner      │    │  Chunker                           │  │
│  │  walk_dir()          │    │  chunk_by_file_type()              │  │
│  │  filter_extensions() │    │  .md → header-aware chunking       │  │
│  │  check_mtime_hash()  │    │  .py/.ts/.js → function-aware      │  │
│  └──────────────────────┘    │  .yaml/.json → top-level keys      │  │
│                               └────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────────────┐    ┌────────────────────────────────────┐  │
│  │  Change Detector     │    │  Embedder                          │  │
│  │  (reads index DB)    │    │  sentence-transformers             │  │
│  │  new / changed /     │    │  all-MiniLM-L6-v2 (local, free)   │  │
│  │  deleted files       │    │  OR openai text-embedding-3-small  │  │
│  └──────────────────────┘    └────────────────────────────────────┘  │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
          ▲
          │ reads source dirs from
          ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         Configuration Layer                           │
│                                                                       │
│  pagex.yaml / .env                                                    │
│  - sources: [{name, path, type}]                                      │
│  - db_path: ~/.pagex/index.db                                         │
│  - embedding_model: local | openai                                    │
│  - file_extensions: [.md, .ts, .js, .py, .yaml, .json]               │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Component Responsibilities

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| `cli.py` | Parse CLI args, call query engine or indexer, format output for terminal | Query Engine, Indexer |
| `mcp_server.py` | Expose `search_index` and `get_file` tools over stdio JSON-RPC | Query Engine only |
| `api.py` | Python-callable `query()` and `index()` functions | Query Engine, Indexer |
| `query_engine.py` | Embed query, run vector similarity search, rank and return results | Vector Store (sqlite-vec), Index State DB |
| `indexer.py` | Orchestrate full or incremental index run across configured sources | Source Scanner, Change Detector, Chunker, Embedder, both DBs |
| `scanner.py` | Walk source directories, filter by extension, yield file paths | Indexer |
| `change_detector.py` | Compare current mtime/hash against index DB, categorise as new/changed/deleted | Index State DB |
| `chunker.py` | Split file content into indexable chunks by file type | Indexer |
| `embedder.py` | Call embedding model (local or API) and return float vectors | Indexer, Query Engine |
| `store.py` | Read/write abstraction over sqlite-vec + index state SQLite DB | Indexer, Query Engine |
| `config.py` | Load `pagex.yaml` + `.env`, expose typed config object | All components |

---

## Recommended Project Structure

```
pagex/
├── pageindex/                # EXISTING — do not modify
│   ├── __init__.py
│   ├── page_index.py
│   ├── page_index_md.py
│   └── utils.py
│
├── pagex/                    # NEW — the RAG + MCP layer
│   ├── __init__.py           # Exports: query(), index(), Config
│   ├── config.py             # Load pagex.yaml + .env, typed Config dataclass
│   ├── indexer.py            # Indexing pipeline orchestrator
│   ├── scanner.py            # Source directory walker + file filter
│   ├── change_detector.py    # mtime + hash change detection vs DB
│   ├── chunker.py            # File-type-aware content chunking
│   ├── embedder.py           # Embedding abstraction (local / OpenAI)
│   ├── store.py              # DB read/write (sqlite-vec + state DB)
│   ├── query_engine.py       # Query embedding + similarity search + ranking
│   └── mcp_server.py         # FastMCP server exposing search tools
│
├── pagex_cli.py              # NEW CLI entry point: pagex index / pagex search
├── pagex.yaml                # NEW config: sources, db_path, embedding settings
│
├── run_pageindex.py          # EXISTING CLI entry point (unchanged)
├── requirements.txt          # Add: mcp, sentence-transformers, sqlite-vec
├── pixi.toml                 # Add new pypi-dependencies
└── .planning/
```

### Structure Rationale

- **`pagex/` package separate from `pageindex/`:** The existing `pageindex/` package is a stable third-party-style library used as-is. New code lives in a co-equal `pagex/` package. This keeps concerns separated and avoids contaminating the existing module.
- **`store.py` as single DB gateway:** Both indexer and query engine go through this one module. Prevents schema drift — only `store.py` knows the DB schema.
- **`mcp_server.py` calls query engine only:** The MCP server never touches the DB directly or runs indexing. It is a thin adapter that translates MCP tool calls into `query_engine.py` calls.
- **`config.py` as shared root:** All components receive a `Config` object; none of them read files or env vars themselves.

---

## Architectural Patterns

### Pattern 1: Shared Query Core (CLI / MCP / API converge here)

**What:** All three access surfaces (CLI, MCP server, Python API) call the same `query_engine.query()` function. They differ only in how they format and return results.

**When to use:** Any time you have multiple access patterns for the same underlying operation. Prevents the query logic from being duplicated or diverging across surfaces.

**Trade-offs:** Requires the query engine to be synchronous-friendly (for CLI/API) and async-compatible (for MCP's FastMCP). Use `asyncio.run()` from synchronous callers.

**Example:**

```python
# query_engine.py — the single shared core
def query(text: str, top_k: int = 10, config: Config) -> list[SearchResult]:
    vec = embedder.embed(text, config)
    rows = store.vector_search(vec, top_k, config)
    return [SearchResult.from_row(r) for r in rows]

# cli.py — formats for terminal
results = query_engine.query(args.text, config=cfg)
for r in results: print(f"{r.score:.2f}  {r.path}")

# mcp_server.py — returns full file content for Claude Code
@mcp.tool()
def search_index(query: str, top_k: int = 5) -> list[dict]:
    results = query_engine.query(query, top_k=top_k, config=cfg)
    return [{"path": r.path, "content": r.content, "score": r.score} for r in results]

# api.py — returns structured Python objects
def search(text: str, top_k: int = 10) -> list[SearchResult]:
    return query_engine.query(text, top_k=top_k, config=load_config())
```

---

### Pattern 2: MCP Server via FastMCP + Stdio Transport

**What:** Use `mcp` (the official Python SDK, v1.x) with the `FastMCP` class. Register tools with `@mcp.tool()`. Run with `mcp.run()` which defaults to stdio transport. Register with Claude Code via `claude mcp add --transport stdio pagex -- python pagex/mcp_server.py`.

**When to use:** This is the only correct approach for a local MCP server that Claude Code uses. The MCP SDK's stdio transport is what Claude Code expects for local process-based servers.

**Trade-offs:** Stdio means the process must never write anything to stdout except JSON-RPC messages. Use `sys.stderr` for any debug output. FastMCP handles all protocol negotiation and JSON-RPC framing automatically.

**Example:**

```python
# pagex/mcp_server.py
import sys
from mcp.server.fastmcp import FastMCP
from pagex import config as cfg_module, query_engine

mcp = FastMCP("pagex", instructions="Search your indexed agent library files.")

@mcp.tool()
def search_index(query: str, top_k: int = 5) -> list[dict]:
    """Search the indexed agent file library. Returns file paths, content, and relevance scores."""
    cfg = cfg_module.load()
    results = query_engine.query(query, top_k=top_k, config=cfg)
    return [{"path": r.path, "content": r.content, "score": r.score, "type": r.file_type} for r in results]

@mcp.tool()
def get_file(path: str) -> str:
    """Return the full content of a file from the index by its path."""
    cfg = cfg_module.load()
    return query_engine.get_file_content(path, config=cfg)

if __name__ == "__main__":
    mcp.run()  # stdio transport by default
```

**Claude Code registration (project-scoped, committed to .mcp.json):**

```json
{
  "mcpServers": {
    "pagex": {
      "type": "stdio",
      "command": "python",
      "args": ["${PROJECT_ROOT}/pagex/mcp_server.py"],
      "env": {
        "PAGEX_CONFIG": "${PROJECT_ROOT}/pagex.yaml"
      }
    }
  }
}
```

**Or via CLI:**

```bash
claude mcp add --transport stdio --scope project pagex -- python /path/to/pagex/mcp_server.py
```

---

### Pattern 3: Incremental Indexing via mtime + Content Hash

**What:** Maintain a SQLite `files` table with `path`, `mtime`, `content_hash`, and `indexed_at`. On each index run, walk source dirs, compare each file's current mtime against DB. If mtime matches, skip (no re-read needed). If mtime changed, re-read file and compare `sha256(content)` — if hash unchanged (e.g. touch-only), skip re-embedding. Only embed if content actually changed.

**When to use:** Every incremental index run. Makes re-indexing fast: unchanged files cost one `os.stat()` call each; only genuinely modified files pay the full embed cost.

**Trade-offs:** Two-level check (mtime then hash) is the pragmatic optimum. mtime-only is fast but can miss content-identical re-writes. Hash-only is expensive (must read every file). Combined gives best of both.

**Example:**

```python
# change_detector.py
import os, hashlib
from store import Store

def diff_files(paths: list[str], store: Store) -> tuple[list, list, list]:
    """Returns (new_paths, changed_paths, deleted_paths)."""
    db_records = {r.path: r for r in store.get_all_file_records()}
    current = set()
    new, changed = [], []

    for path in paths:
        current.add(path)
        stat = os.stat(path)
        mtime = stat.st_mtime
        record = db_records.get(path)

        if record is None:
            new.append(path)
        elif mtime != record.mtime:
            content_hash = sha256_file(path)
            if content_hash != record.content_hash:
                changed.append(path)
            else:
                store.update_mtime(path, mtime)  # update mtime, skip re-embed
        # else: mtime matches, skip entirely

    deleted = [p for p in db_records if p not in current]
    return new, changed, deleted

def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
```

---

### Pattern 4: Multi-Source Configuration

**What:** Sources are a list of typed entries in `pagex.yaml`. Each source has a `name` (logical label), `path` (filesystem path, supports `~` and env vars), and optional `type` hint (`skills`, `agents`, `repos`, `docs`). The scanner resolves paths once at startup. Source metadata is stored with each indexed chunk so queries can filter by source.

**When to use:** From day one. Encoding source structure in config (not code) means adding new source directories requires no code changes.

**Example:**

```yaml
# pagex.yaml
sources:
  - name: "claude-skills"
    path: "~/.claude/skills"
    type: "skills"
  - name: "pi-agents"
    path: "~/dev/pi-agents"
    type: "agents"
  - name: "openclaw-ext"
    path: "~/Development/Tools/openclaw/extens"
    type: "repos"

db_path: "~/.pagex/index.db"
embedding_model: "local"   # local | openai
file_extensions: [".md", ".ts", ".js", ".py", ".yaml", ".json"]
```

```python
# config.py
from dataclasses import dataclass
from pathlib import Path
import yaml, os

@dataclass
class Source:
    name: str
    path: Path
    type: str = "general"

@dataclass
class Config:
    sources: list[Source]
    db_path: Path
    embedding_model: str
    file_extensions: list[str]

def load(config_path: str = "pagex.yaml") -> Config:
    with open(config_path) as f:
        raw = yaml.safe_load(f)
    sources = [Source(name=s["name"], path=Path(s["path"]).expanduser(), type=s.get("type", "general"))
               for s in raw["sources"]]
    return Config(
        sources=sources,
        db_path=Path(raw.get("db_path", "~/.pagex/index.db")).expanduser(),
        embedding_model=raw.get("embedding_model", "local"),
        file_extensions=raw.get("file_extensions", [".md", ".py", ".ts"]),
    )
```

---

## Data Flow

### Indexing Flow

```
pagex index (CLI trigger)
    ↓
config.load() → Config(sources=[...], db_path, ...)
    ↓
indexer.run(config)
    ↓
scanner.scan(source) → [file_paths]        # for each source dir
    ↓
change_detector.diff_files(paths, store)
    → new_paths, changed_paths, deleted_paths
    ↓
[for each new/changed path]
    chunker.chunk(path, file_type) → [Chunk(content, metadata)]
    embedder.embed([chunk.content]) → [float[]]
    store.upsert_chunks(path, chunks, embeddings)
    store.update_file_record(path, mtime, hash)
    ↓
[for each deleted path]
    store.delete_file(path)   # removes chunks + file record
```

### Query Flow

```
User: pagex search "tool that handles slack messages"
   OR Claude Code calls MCP tool search_index(query="...")
   OR Python: pagex.query("...")
    ↓
query_engine.query(text, top_k, config)
    ↓
embedder.embed(text) → query_vector [float[]]
    ↓
store.vector_search(query_vector, top_k) → [(chunk_id, distance, metadata)]
    ↓
store.fetch_chunk_content([chunk_ids]) → [SearchResult]
    ↓
Format per access pattern:
  CLI: snippet + path + score table
  MCP: [{"path": ..., "content": full_file_content, "score": ...}]
  API: list[SearchResult]
```

### Key Data Flows

1. **Index state persistence:** Every indexed file writes a record to `files` table (path, mtime, sha256). Chunks write to `chunks` table with embedding stored as BLOB in `vec_items` table (sqlite-vec). Foreign keys link chunks to files; deleting a file cascades to its chunks.

2. **Query vector path:** Query text → same embedder used during indexing → cosine similarity search in sqlite-vec → retrieve top-k chunk rows → join with `files` table for path metadata → return to caller.

3. **MCP result format:** Claude Code expects tool results as JSON-serialisable dicts or text. For `search_index`, return the full file content (not just a snippet) plus path and score — Claude Code is the consumer and will read/reason over the content itself. The `get_file` tool exists for when Claude wants a specific file it already knows the path of.

---

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| OpenAI Embeddings API | `openai.embeddings.create(model="text-embedding-3-small", input=[...])` | Optional; only when `embedding_model: openai` in config. Batching important — send 100+ chunks per request. |
| sqlite-vec extension | `sqlite3` + `sqlite_vec.load(conn)` extension loading | Pure C, no server. Loaded as SQLite extension at connection open. Ships as Python wheel: `pip install sqlite-vec`. |
| MCP Python SDK | `from mcp.server.fastmcp import FastMCP` | `pip install mcp`. Use `mcp.run()` for stdio. Never `print()` — breaks JSON-RPC. |
| sentence-transformers | `SentenceTransformer("all-MiniLM-L6-v2").encode(texts)` | Local embedding, free, 384-dim vectors. ~80MB model download on first use. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `mcp_server` ↔ `query_engine` | Direct Python function call | MCP server imports query_engine; no IPC needed. Single process. |
| `indexer` ↔ `store` | Direct function calls | Indexer calls store.upsert_*(); store is the only module that touches DB. |
| `query_engine` ↔ `store` | Direct function calls | Query engine calls store.vector_search(). |
| `pagex/` ↔ `pageindex/` | Python import only if using LLM-enriched chunking | `pageindex/page_index_md.py` can be called from chunker to get richer chunk summaries for Markdown files, but is optional for v1. |
| CLI ↔ `pagex/` package | Python import | `pagex_cli.py` imports `pagex.indexer` and `pagex.query_engine`. |

---

## Anti-Patterns

### Anti-Pattern 1: Separate query logic per access surface

**What people do:** Implement query logic inline in the CLI command, then duplicate it in the MCP server when adding that later.

**Why it's wrong:** Query logic diverges. A fix to result ranking in the CLI doesn't fix MCP, and vice versa. Doubles the test surface.

**Do this instead:** All three surfaces call `query_engine.query()`. CLI/MCP/API are format adapters only — they never contain retrieval logic.

---

### Anti-Pattern 2: MCP server directly reading the DB

**What people do:** Expose the SQLite path in the MCP server and query it directly with raw SQL.

**Why it's wrong:** Tightly couples the MCP server to the DB schema. Schema changes break the server. Also bypasses the shared embedding + similarity search abstraction.

**Do this instead:** MCP server calls `query_engine.query()`. The query engine owns all DB interaction via `store.py`.

---

### Anti-Pattern 3: Re-embedding all files on every index run

**What people do:** Skip change detection, always process every file.

**Why it's wrong:** Embedding is the slow/expensive operation (local inference or API cost). For a library of 1000 files, full re-embed takes minutes. Manual re-index command becomes unusable.

**Do this instead:** mtime + hash two-level check. Only files with genuinely changed content are re-embedded. A 1000-file library with 5 changed files should complete in seconds.

---

### Anti-Pattern 4: `print()` in MCP server code

**What people do:** Add debug prints to the MCP server for development.

**Why it's wrong:** The MCP stdio transport uses stdout exclusively for JSON-RPC messages. Any non-JSON-RPC text on stdout crashes the protocol and makes Claude Code report "server error" or "connection closed".

**Do this instead:** Use `sys.stderr` for all debug output, or use Python `logging` directed to stderr. FastMCP's own `log_level` parameter logs to stderr automatically.

---

### Anti-Pattern 5: Storing embeddings as JSON arrays

**What people do:** Store float vectors as `json.dumps(vector)` text in SQLite.

**Why it's wrong:** JSON text encoding of a 384-float vector is ~2KB and slow to parse. sqlite-vec expects binary BLOBs (`struct.pack("384f", *vec)`). Bypassing sqlite-vec's storage means bypassing its vector index and getting O(n) linear scan instead of ANN search.

**Do this instead:** Use `sqlite_vec`'s native `vec0` virtual table. Let the extension handle serialisation. Use `sqlite_vec.serialize_float32(vector)` if you need to pass vectors manually.

---

## Build Order Implications

Dependencies flow upward in this order. Build bottom-to-top:

```
Phase 1: Foundation
  config.py          → no deps within pagex/
  store.py           → depends on config.py (for db_path)
  embedder.py        → depends on config.py (for embedding_model)

Phase 2: Indexing pipeline
  scanner.py         → depends on config.py
  change_detector.py → depends on store.py
  chunker.py         → no deps within pagex/
  indexer.py         → depends on scanner, change_detector, chunker, embedder, store

Phase 3: Query pipeline
  query_engine.py    → depends on embedder, store

Phase 4: Access surfaces (can be built in parallel after Phase 3)
  pagex_cli.py       → depends on indexer, query_engine, config
  mcp_server.py      → depends on query_engine, config
  api.py (__init__)  → depends on indexer, query_engine, config
```

This order means:
- Phase 1 can be tested in isolation with unit tests.
- Phase 2 produces a working `pagex index` before any query surface exists.
- Phase 3 produces a working `pagex search` before MCP is wired.
- Phase 4 adds Claude Code integration and the Python API once the core is proven.

---

## Scaling Considerations

This is a local-only personal tool. Scale is measured in files indexed (expected: hundreds to low thousands), not concurrent users.

| Scale | Architecture Adjustments |
|-------|--------------------------|
| < 1000 files | sqlite-vec is sufficient; no tuning needed; full scan on query is fine |
| 1000–10,000 files | Enable sqlite-vec's ANN index (HNSW); batch embeddings (100/call for OpenAI, larger batches for local) |
| > 10,000 files | Consider splitting DB per source; or migrate to ChromaDB/Qdrant for better ANN; both support the same query interface pattern |

**First likely bottleneck:** Embedding speed during initial full index. Local sentence-transformers processes ~500 chunks/minute on CPU. For 5000 chunks, expect ~10 min first run. Subsequent incremental runs are fast.

**Second likely bottleneck:** MCP output size. Claude Code warns at 10,000 token tool outputs. If returning full file content in search results, limit `top_k` to 3–5 for MCP queries, or return snippet + path and rely on `get_file` for full content.

---

## Sources

- MCP Python SDK official docs via Context7: `https://github.com/modelcontextprotocol/python-sdk` — HIGH confidence
- Claude Code MCP documentation: `https://code.claude.com/docs/en/mcp` — HIGH confidence (official Anthropic docs, fetched directly)
- sqlite-vec GitHub: `https://github.com/asg017/sqlite-vec` — HIGH confidence (official repo)
- LangChain incremental indexing with record manager hash approach: `https://blog.langchain.com/syncing-data-sources-to-vector-stores/` — MEDIUM confidence (verified pattern, not using LangChain directly)
- RAG in SQLite patterns: `https://towardsdatascience.com/retrieval-augmented-generation-in-sqlite/` — MEDIUM confidence

---

*Architecture research for: PageX vector RAG + MCP server*
*Researched: 2026-02-23*
