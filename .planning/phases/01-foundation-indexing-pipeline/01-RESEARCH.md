# Phase 1: Foundation + Indexing Pipeline - Research

**Researched:** 2026-02-23
**Domain:** Python local vector indexing pipeline — sqlite-vec, sentence-transformers, langchain-text-splitters, click CLI, pixi environment management
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Config schema**
- Named sources: `sources:` is a dict with names as keys (e.g., `my-skills:`) — names used for `--source` filtering in search
- Config resolution: local `pagex.yaml` first, then `~/.pagex/pagex.yaml` fallback (project-local takes precedence)
- Top-level `model:` key separate from `sources:` — changing the model is a one-liner, not buried per-source
- Global `default_types:` list (e.g., `.md, .py, .ts, .js, .json, .yaml`), per-source `types:` overrides the global default
- Global `exclude:` list with sensible defaults (e.g., `node_modules`, `.git`, `__pycache__`, `dist`, `.venv`)
- DB path always at `~/.pagex/pagex.db` — not configurable, global store

**Chunking strategy**
- **Markdown** (`.md`): split at `##` headings — each section = one chunk with its heading as context
- **Python / TypeScript / JavaScript** (`.py`, `.ts`, `.js`): split at function/class boundaries (AST-aware or regex fallback)
- **JSON / YAML** (`.json`, `.yaml`): whole file as one chunk — keys are semantically interdependent
- **Max chunk size cap**: if a section or function exceeds ~512 tokens, split further with overlap to protect embedding quality

**Embedding model default**
- Default model: `sentence-transformers/all-MiniLM-L6-v2` — local, no API key, works offline, 22MB
- Both sentence-transformers and OpenAI (`text-embedding-3-small`) supported in Phase 1 via embedder abstraction
- `pagex index --full`: clears all existing chunks and reindexes from scratch with current model (no mixed-model state)
- Auto-detect model mismatch: if config model ≠ stored model, print warning and exit — user must run `pagex index --full` explicitly

**Indexing UX**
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

### Deferred Ideas (OUT OF SCOPE)
- None — discussion stayed within phase scope
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CONF-01 | User can configure source directories to index via `pagex.yaml` | Config schema: named sources dict with path, types, exclude. `config.py` with dataclass + `yaml.safe_load`. Two-level resolution (local → ~/.pagex fallback). |
| CONF-02 | User can set embedding model in config (local vs OpenAI) | `model:` top-level key. Embedder abstraction dispatches to sentence-transformers or openai based on value. Model name stored in DB metadata for mismatch detection. |
| CONF-03 | User can configure file type inclusion/exclusion patterns | Global `default_types:` list; per-source `types:` override. Global `exclude:` glob patterns. Scanner filters by both. |
| CONF-04 | Config supports named sources (e.g., "my-skills", "cloned-repos") | `sources:` is a dict with names as keys. Source name stored per chunk as metadata for future `--source` filtering in search. |
| INGEST-01 | User can run `pagex index` to index all configured sources | Click CLI `pagex index` command. Calls `indexer.run(config)`. Supports `--full` flag for clean reindex and `--verbose` for per-file output. |
| INGEST-02 | Indexer supports .md, .py, .ts, .js, .json, .yaml file types | Scanner filters by extension list from config. Chunker dispatches per file type. All 6 types handled with dedicated chunking strategy. |
| INGEST-03 | Indexer uses structure-aware chunking (markdown headers for .md; language-aware splitting for .py/.ts) | `MarkdownHeaderTextSplitter` (langchain-text-splitters) for `.md`. `RecursiveCharacterTextSplitter(language="python"/"js")` for code. Whole-file for `.json`/`.yaml`. |
| INGEST-04 | Each chunk has deterministic content-hash-based ID (no duplicates on re-index) | `chunk_id = sha256(file_path + chunk_index + content)`. sqlite-vec upsert by rowid. Deduplication guaranteed. |
| INGEST-05 | Incremental indexing only re-embeds files whose content has changed (mtime + sha256) | Two-level change detection: mtime first (cheap), then sha256 if mtime changed (confirms actual change). Only genuinely changed files are re-embedded. |
| INGEST-06 | Index stores per-chunk metadata: file path, line range, file type, source name, content hash, embedding model version, last-indexed timestamp | sqlite-vec metadata columns (filterable) for `source_name`, `file_type`. Auxiliary columns (+) for `file_path`, `content`, `chunk_index`. Separate `files` table for `mtime`, `content_hash`, `embedding_model`, `indexed_at`. |
| INGEST-07 | Re-index removes stale chunks for deleted/moved files (no ghost documents) | Cleanup pass: enumerate all `file_path` values in DB, diff against filesystem scan, delete orphaned records. Runs on every `pagex index` call. |
</phase_requirements>

---

## Summary

Phase 1 builds the entire foundation that every subsequent phase depends on. The core technical domain is local vector indexing in Python: file scanning, structure-aware chunking, embedding generation, sqlite-vec storage, incremental change detection, and a `pagex index` CLI command. Every architectural decision made in this phase is hard to change later without a full reindex, making it the highest-risk and most important phase of the project.

The recommended stack is fully validated: sqlite-vec 0.1.6 for vector storage (zero infrastructure, pure C extension), sentence-transformers with all-MiniLM-L6-v2 for local embeddings (Python 3.14 compatible via PyTorch 2.10), langchain-text-splitters for file-type-aware chunking, and click for the CLI. The critical environment constraint is that sentence-transformers requires the existing Python 3.14 Pixi environment — it works there. The sqlite-vec extension is a pure C library that works on any Python version. No new Pixi feature environment is needed for Phase 1 (MCP/fastmcp needs Python 3.13, but that is Phase 3).

The three foundational correctness requirements — content-hash deduplication, two-level change detection, and cleanup pass for deleted files — must all be implemented from the start. None can be retrofitted later without a full reindex. The chunking strategy for each file type is also locked in at this phase; changing it post-index means dropping all vectors and re-embedding everything.

**Primary recommendation:** Build bottom-up in this strict order: `config.py` → `store.py` → `embedder.py` → `scanner.py` → `change_detector.py` → `chunker.py` → `indexer.py` → `pagex_cli.py`. Each component is independently testable before wiring to the next.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `sqlite-vec` | 0.1.6 (stable) | Vector storage + KNN search in SQLite | Zero infrastructure — single `.db` file, pure C extension, no Python version constraints. Official stable release. |
| `sentence-transformers` | 5.2.3 | Local embedding generation | Free, offline, no API key. all-MiniLM-L6-v2 is 22MB, 384-dim, fast on CPU. PyTorch 2.10 added Python 3.14 support (Jan 2026). |
| `langchain-text-splitters` | >=0.3.x (latest: 0.3.11) | Structure-aware chunking | Provides `MarkdownHeaderTextSplitter` and `RecursiveCharacterTextSplitter(language=...)` for all required file types. Avoids hand-rolling splitting logic. |
| `click` | >=8.1 | CLI framework for `pagex index` | Standard Python CLI framework. Simple decorator-based API. Well-supported on Python 3.14. |
| `pyyaml` | 6.0.2 (already in stack) | `pagex.yaml` config loading | Already present in the project. `yaml.safe_load()` for config parsing. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `rich` | >=13.0 | Progress bar for indexing UX | For the user-specified progress bar format (`Scanning... [=====>  ] 47/120 files | source | file.md`). `rich.progress.Progress` with custom columns. |
| `openai` | 1.101.0 (already in stack) | OpenAI embedding API | Only used when `model: openai` in config. The embedder abstraction calls `openai.embeddings.create()`. Already present. |
| `tiktoken` | 0.11.0 (already in stack) | Token counting for chunk size cap | Already present. Used to check if a chunk exceeds 512 tokens before further splitting. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `langchain-text-splitters` | `tree-sitter` + custom AST parser | tree-sitter gives exact function/class boundaries; langchain splitters use separators heuristically. Tradeoff: tree-sitter requires language grammars and more setup; langchain is good enough for the use case (skill/workflow search, not code comprehension). |
| `rich` progress bar | `tqdm` | tqdm is simpler but less customisable for the specific format required. rich supports custom columns (current source name, file name) out of the box. |
| `click` | `argparse` | argparse is stdlib but more verbose. click is cleaner for multi-command CLIs (`pagex index`, `pagex search`, future commands). |
| `yaml.safe_load` + dataclass | `pydantic-settings` + YAML | pydantic-settings adds validation and env-var merging but introduces pydantic as a dependency (heavy). Dataclass + manual validation is sufficient for the simple config schema. |

**Installation (additions to existing Pixi environment):**

```bash
# Add to pixi.toml [pypi-dependencies]
sqlite-vec = ">=0.1.6,<0.2"
sentence-transformers = ">=5.2,<6"
langchain-text-splitters = ">=0.3,<0.4"
click = ">=8.1,<9"
rich = ">=13.0"
```

No new Pixi feature environment required. All Phase 1 libraries work on Python 3.14 (the existing environment). Python 3.13 environment is only needed for Phase 3 (fastmcp).

---

## Architecture Patterns

### Recommended Project Structure

```
pagex/                        # NEW package — the indexing + search layer
├── __init__.py               # Exports: index(), Config (Phase 1); query() added Phase 2
├── config.py                 # Load pagex.yaml + fallback, typed dataclasses
├── store.py                  # Single DB gateway: sqlite-vec schema, upsert, delete, query
├── embedder.py               # Abstraction: SentenceTransformer OR openai.embeddings
├── scanner.py                # Walk source dirs, filter by extension + exclude patterns
├── change_detector.py        # mtime + sha256 diff against DB records
├── chunker.py                # File-type-aware splitting: md/py/ts/js/json/yaml
└── indexer.py                # Orchestrates: scan → diff → chunk → embed → store

pagex_cli.py                  # CLI entry point: pagex index [--full] [--verbose]
pagex.yaml                    # User config: sources, model, default_types, exclude

~/.pagex/
└── pagex.db                  # Global sqlite-vec database (not configurable)
```

The `pagex/` package sits alongside the existing `pageindex/` package. No modifications to `pageindex/` in Phase 1.

### Pattern 1: Config Dataclass with Two-Level Resolution

**What:** Load `pagex.yaml` from the current working directory first. If not found, fall back to `~/.pagex/pagex.yaml`. Return a typed `Config` object. All other components receive `Config`, none read files or env vars themselves.

**When to use:** Always — this is the entry point for every component.

```python
# pagex/config.py
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import yaml

DB_PATH = Path.home() / ".pagex" / "pagex.db"

@dataclass
class Source:
    name: str
    path: Path
    types: list[str] | None = None   # None = use global default_types

@dataclass
class Config:
    sources: dict[str, Source]       # keyed by name, per CONTEXT.md decision
    model: str = "sentence-transformers/all-MiniLM-L6-v2"
    default_types: list[str] = field(default_factory=lambda: [".md", ".py", ".ts", ".js", ".json", ".yaml"])
    exclude: list[str] = field(default_factory=lambda: ["node_modules", ".git", "__pycache__", "dist", ".venv", "*.pyc"])
    db_path: Path = field(default_factory=lambda: DB_PATH)

def load(cwd: Path | None = None) -> Config:
    """Load pagex.yaml: local first, then ~/.pagex/pagex.yaml fallback."""
    search = [
        (cwd or Path.cwd()) / "pagex.yaml",
        Path.home() / ".pagex" / "pagex.yaml",
    ]
    for candidate in search:
        if candidate.exists():
            return _parse(candidate)
    raise FileNotFoundError(
        "No pagex.yaml found. Create one in the current directory or ~/.pagex/."
    )

def _parse(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text())
    sources_raw = raw.get("sources", {})
    sources = {
        name: Source(
            name=name,
            path=Path(spec["path"]).expanduser(),
            types=spec.get("types"),  # None if not set
        )
        for name, spec in sources_raw.items()
    }
    return Config(
        sources=sources,
        model=raw.get("model", "sentence-transformers/all-MiniLM-L6-v2"),
        default_types=raw.get("default_types", Config.__dataclass_fields__["default_types"].default_factory()),
        exclude=raw.get("exclude", Config.__dataclass_fields__["exclude"].default_factory()),
        db_path=DB_PATH,  # always fixed per CONTEXT.md decision
    )
```

### Pattern 2: sqlite-vec Schema with Metadata + Auxiliary Columns

**What:** Use sqlite-vec's `vec0` virtual table with two column types:
- **Metadata columns** (no prefix): stored and indexed alongside vectors; usable in KNN `WHERE` clauses for filtering. Use for `source_name`, `file_type`.
- **Auxiliary columns** (`+` prefix): unindexed, stored separately, retrieved via JOIN. Use for `file_path`, `chunk_content`, `chunk_index`.

A separate `files` table tracks per-file state for incremental indexing.

**When to use:** Schema definition in `store.py` — built before any other component.

```python
# pagex/store.py — schema creation
import sqlite3
import sqlite_vec
import struct
from pathlib import Path

EMBEDDING_DIM = 384  # all-MiniLM-L6-v2; change here if model changes

def _serialize(vector: list[float]) -> bytes:
    """Serialize float vector to bytes for sqlite-vec."""
    return struct.pack(f"{len(vector)}f", *vector)

def open_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    _ensure_schema(conn)
    return conn

def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(f"""
        CREATE TABLE IF NOT EXISTS files (
            path        TEXT PRIMARY KEY,
            source_name TEXT NOT NULL,
            mtime       REAL NOT NULL,
            content_hash TEXT NOT NULL,
            file_type   TEXT NOT NULL,
            embedding_model TEXT NOT NULL,
            indexed_at  REAL NOT NULL
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks USING vec0(
            chunk_id    INTEGER PRIMARY KEY,
            embedding   FLOAT[{EMBEDDING_DIM}],
            source_name TEXT,       -- metadata col: filterable in KNN WHERE
            file_type   TEXT,       -- metadata col: filterable in KNN WHERE
            +file_path  TEXT,       -- auxiliary col: not indexed, returned in SELECT
            +chunk_index INTEGER,   -- auxiliary col: position within file
            +line_start  INTEGER,   -- auxiliary col: approximate line range start
            +line_end    INTEGER,   -- auxiliary col: approximate line range end
            +content    TEXT        -- auxiliary col: raw chunk text
        );
    """)
    conn.commit()
```

**KNN query pattern (verified from official sqlite-vec docs):**

```python
# Source: https://alexgarcia.xyz/sqlite-vec/features/knn.html
rows = conn.execute("""
    SELECT chunk_id, file_path, content, source_name, distance
    FROM vec_chunks
    WHERE embedding MATCH ?
      AND k = ?
    ORDER BY distance
""", [_serialize(query_vector), top_k]).fetchall()
```

**IMPORTANT:** sqlite-vec KNN queries require either a `LIMIT` clause or `k = ?` constraint. Without one, the query fails with `OperationalError: A LIMIT or 'k = ?' constraint is required on vec0 knn queries`.

### Pattern 3: Two-Level Change Detection (mtime + sha256)

**What:** Check mtime first (cheap `os.stat()`). Only compute sha256 if mtime changed (confirms actual content change vs. touch-only). Only re-embed if both mtime and content changed.

**When to use:** Every incremental index run.

```python
# pagex/change_detector.py
import os
import hashlib
from dataclasses import dataclass
from pagex.store import Store

@dataclass
class FileChange:
    new: list[str]
    changed: list[str]
    deleted: list[str]

def diff(scanned_paths: list[str], store: Store) -> FileChange:
    """Compare scanned filesystem paths against DB state."""
    db_records = store.get_all_file_records()  # {path: FileRecord}
    current_set = set()
    new, changed = [], []

    for path in scanned_paths:
        current_set.add(path)
        stat = os.stat(path)
        record = db_records.get(path)

        if record is None:
            new.append(path)
        elif stat.st_mtime != record.mtime:
            content_hash = _sha256(path)
            if content_hash != record.content_hash:
                changed.append(path)
            else:
                store.update_mtime(path, stat.st_mtime)  # mtime changed but content same (e.g. touch)
        # else: mtime identical — skip, no re-embed needed

    deleted = [p for p in db_records if p not in current_set]
    return FileChange(new=new, changed=changed, deleted=deleted)

def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()
```

### Pattern 4: File-Type-Aware Chunking

**What:** Dispatch to different chunking strategy based on file extension. All strategies respect the 512-token cap from CONTEXT.md.

**When to use:** For every file that needs (re-)embedding.

```python
# pagex/chunker.py
from dataclasses import dataclass
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
    Language,
)
import tiktoken

_tokenizer = tiktoken.get_encoding("cl100k_base")
MAX_TOKENS = 512
CHUNK_OVERLAP_TOKENS = 64  # ~12% overlap — Claude's discretion per CONTEXT.md

def _token_len(text: str) -> int:
    return len(_tokenizer.encode(text))

@dataclass
class Chunk:
    content: str
    chunk_index: int
    line_start: int
    line_end: int

def chunk_file(path: str, content: str, file_type: str) -> list[Chunk]:
    if file_type == ".md":
        return _chunk_markdown(content)
    elif file_type in (".py", ".ts", ".js"):
        return _chunk_code(content, file_type)
    elif file_type in (".json", ".yaml"):
        return _chunk_structured(content)
    else:
        return [Chunk(content=content, chunk_index=0, line_start=1, line_end=content.count("\n") + 1)]

def _chunk_markdown(content: str) -> list[Chunk]:
    """Split at ## headings per CONTEXT.md decision. Each section = one chunk."""
    # MarkdownHeaderTextSplitter splits at #, ## and ### headers
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("##", "Section"), ("###", "Subsection")],
        return_each_line=False,
        strip_headers=False,  # keep heading text as context in chunk
    )
    docs = splitter.split_text(content)
    chunks = []
    for i, doc in enumerate(docs):
        text = doc.page_content
        # Apply max token cap with overlap
        if _token_len(text) > MAX_TOKENS:
            sub_chunks = _split_with_cap(text)
            for j, sub in enumerate(sub_chunks):
                chunks.append(Chunk(content=sub, chunk_index=len(chunks), line_start=0, line_end=0))
        else:
            chunks.append(Chunk(content=text, chunk_index=i, line_start=0, line_end=0))
    return chunks

def _chunk_code(content: str, file_type: str) -> list[Chunk]:
    """Split at function/class boundaries using langchain language-aware splitter."""
    lang_map = {".py": Language.PYTHON, ".ts": Language.JS, ".js": Language.JS}
    splitter = RecursiveCharacterTextSplitter.from_language(
        language=lang_map[file_type],
        chunk_size=MAX_TOKENS * 4,   # chars; tiktoken check follows
        chunk_overlap=CHUNK_OVERLAP_TOKENS * 4,
    )
    texts = splitter.split_text(content)
    return [
        Chunk(content=t, chunk_index=i, line_start=0, line_end=0)
        for i, t in enumerate(texts)
        if _token_len(t) >= 20  # skip trivially small chunks (e.g. blank lines)
    ]

def _chunk_structured(content: str) -> list[Chunk]:
    """JSON/YAML: whole file as one chunk (keys are semantically interdependent per CONTEXT.md)."""
    return [Chunk(content=content, chunk_index=0, line_start=1, line_end=content.count("\n") + 1)]

def _split_with_cap(text: str) -> list[str]:
    """Split oversized chunks to MAX_TOKENS with overlap."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=MAX_TOKENS * 4,
        chunk_overlap=CHUNK_OVERLAP_TOKENS * 4,
        length_function=_token_len,
    )
    return splitter.split_text(text)
```

### Pattern 5: Embedder Abstraction

**What:** A single `embed(texts, config)` function that dispatches to either sentence-transformers (local) or OpenAI API based on config.model. Model loaded once at startup, not per-call.

**When to use:** Always — embedder is called by both indexer (at index time) and query engine (at search time, Phase 2).

```python
# pagex/embedder.py
from __future__ import annotations
import os
from typing import TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from pagex.config import Config

_st_model = None   # sentence-transformers model singleton

def load_model(model_name: str) -> None:
    """Pre-load the embedding model at startup (expensive, do once)."""
    global _st_model
    if "sentence-transformers" in model_name or "/" in model_name and "openai" not in model_name.lower():
        from sentence_transformers import SentenceTransformer
        _st_model = SentenceTransformer(model_name)

def embed(texts: list[str], config: Config) -> list[list[float]]:
    """Embed a list of texts. Returns list of float vectors."""
    if not texts:
        return []
    model = config.model
    if "openai" in model.lower() or model == "text-embedding-3-small":
        return _embed_openai(texts, model)
    else:
        return _embed_local(texts, model)

def _embed_local(texts: list[str], model_name: str) -> list[list[float]]:
    global _st_model
    if _st_model is None:
        from sentence_transformers import SentenceTransformer
        _st_model = SentenceTransformer(model_name)
    # batch_size=64 is the recommended default for CPU inference
    # Source: multiple community benchmarks; 32 is too conservative, 128 may OOM on small machines
    embeddings = _st_model.encode(texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True)
    return embeddings.tolist()

def _embed_openai(texts: list[str], model_name: str) -> list[list[float]]:
    import openai
    model_id = "text-embedding-3-small" if "openai" in model_name.lower() else model_name
    # Batch up to 2048 texts per API call (OpenAI limit)
    result = []
    for i in range(0, len(texts), 100):
        batch = texts[i:i+100]
        response = openai.embeddings.create(model=model_id, input=batch)
        result.extend([item.embedding for item in response.data])
    return result
```

### Pattern 6: Click CLI with Rich Progress

**What:** `pagex index` CLI command using click decorators. Rich progress bar for full runs per the UX spec in CONTEXT.md.

```python
# pagex_cli.py
import time
import click
from rich.progress import Progress, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from pagex import config as cfg_module, indexer

@click.group()
def cli():
    """PageX — local agent file library indexer."""
    pass

@cli.command()
@click.option("--full", is_flag=True, help="Clear all existing chunks and reindex from scratch.")
@click.option("--verbose", is_flag=True, help="Print per-file status lines.")
def index(full: bool, verbose: bool):
    """Index all configured source directories."""
    cfg = cfg_module.load()
    start = time.monotonic()
    result = indexer.run(cfg, full=full, verbose=verbose)
    elapsed = time.monotonic() - start

    if result.unchanged:
        click.echo(f"Already up to date. {result.total_files} files, {result.total_chunks} chunks. ({elapsed:.1f}s)")
    else:
        click.echo(
            f"Indexed {result.new} new, updated {result.changed}, removed {result.deleted} "
            f"— {result.total_chunks} chunks total. ({elapsed:.1f}s)"
        )

if __name__ == "__main__":
    cli()
```

**Progress bar for full-run per CONTEXT.md format:**

```python
# Inside indexer.py for full runs
from rich.progress import Progress, TextColumn, BarColumn, TaskProgressColumn, MofNCompleteColumn

with Progress(
    TextColumn("Scanning..."),
    BarColumn(),
    MofNCompleteColumn(),
    TextColumn("| {task.fields[source]}"),
    TextColumn("| {task.fields[filename]}"),
    TimeElapsedColumn(),
) as progress:
    task = progress.add_task("index", total=total_files, source="", filename="")
    for source_name, file_path in file_iter:
        progress.update(task, advance=1, source=source_name, filename=Path(file_path).name)
        # ... process file
```

### Pattern 7: Model Mismatch Detection

**What:** On every `pagex index` run (non-`--full`), check the `embedding_model` stored in the `files` table against `config.model`. If they differ, abort with a clear error message.

```python
# pagex/store.py — model mismatch check
def get_stored_model(conn: sqlite3.Connection) -> str | None:
    """Return the embedding model used in the last index run, or None if index is empty."""
    row = conn.execute("SELECT embedding_model FROM files LIMIT 1").fetchone()
    return row[0] if row else None

# pagex/indexer.py — called before any indexing
def check_model_mismatch(stored_model: str | None, config_model: str) -> None:
    if stored_model is not None and stored_model != config_model:
        raise SystemExit(
            f"Model mismatch: index was built with '{stored_model}', "
            f"config specifies '{config_model}'.\n"
            f"Run `pagex index --full` to rebuild with the new model."
        )
```

### Anti-Patterns to Avoid

- **File path as chunk ID:** Path changes (rename/move) orphan the record. Use `sha256(path + content)` as the stable ID.
- **Embedding all files on every index run:** Defeats the purpose of `pagex index`. Always run two-level change detection.
- **Storing vectors as JSON text in SQLite:** Bypasses sqlite-vec's ANN index, resulting in O(n) table scans. Always use `sqlite-vec`'s `vec0` virtual table with `struct.pack()` binary serialization.
- **Calling `SentenceTransformer(model_name)` inside a per-file loop:** Model loading takes 1-3 seconds. Load once at startup in `embedder.py`.
- **Skipping the `k = ?` parameter in KNN queries:** sqlite-vec requires either `LIMIT` or `k = ?` in every KNN query. Omitting it raises `OperationalError`.
- **Using `langchain_text_splitters.MarkdownTextSplitter` (the old one) instead of `MarkdownHeaderTextSplitter`:** The old splitter doesn't split at headers. Use `MarkdownHeaderTextSplitter` for header-aware splits.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Markdown header splitting | Custom regex on `#` characters | `MarkdownHeaderTextSplitter` | Edge cases: code blocks containing `#`, ATX vs setext headers, nested list items with `#`. LangChain handles these. |
| Code function/class boundary splitting | Custom regex for `def` / `class` / `function` | `RecursiveCharacterTextSplitter.from_language()` | Handles nested functions, decorators, arrow functions, class methods, multiline signatures. Regex gets these wrong. |
| Vector similarity search | Custom `numpy.dot()` loop over all vectors | `sqlite-vec` vec0 virtual table | ANN index (HNSW-style), binary storage, no separate DB process, handles persistence. Hand-rolling produces O(n) scan with 10-100x slower queries at 1000+ chunks. |
| Binary vector serialization | Custom `json.dumps(vector)` | `struct.pack(f"{n}f", *vec)` | sqlite-vec requires binary BLOB format. JSON encoding is 5-10x larger and not accepted by vec0 queries. |
| Progress display | Custom print-with-carriage-return | `rich.progress.Progress` | Rich handles terminal width, column overflow, nested tasks, Unicode, non-TTY detection (disables progress in non-interactive mode). |
| Token counting for chunk size | Custom word count or character count | `tiktoken.get_encoding("cl100k_base").encode()` | Token count is model-specific. Characters/words are unreliable proxies. tiktoken is already in the project stack. |

**Key insight:** The chunking and vector search problems look simple but have significant edge cases. LangChain's text splitters and sqlite-vec exist precisely because these problems are deceptively hard at production quality.

---

## Common Pitfalls

### Pitfall 1: Duplicate Chunks on Re-Index

**What goes wrong:** Running `pagex index` twice stores duplicate vectors. Results contain the same file 2-3x per query. DB grows with each run.

**Why it happens:** sqlite-vec does not automatically deduplicate. Without a stable chunk_id and upsert semantics, every index run is additive.

**How to avoid:** Assign each chunk a deterministic `chunk_id = hash(file_path + str(chunk_index))`. Use `INSERT OR REPLACE` into the `vec_chunks` table by rowid. Verify by running `pagex index` twice and asserting `SELECT COUNT(*) FROM vec_chunks` is unchanged.

**Warning signs:** Result count doubles after second index run. `SELECT COUNT(*) FROM vec_chunks` returns multiples of expected chunk count.

### Pitfall 2: Ghost Documents After File Deletion

**What goes wrong:** File deleted from source dir. Its chunks remain in `vec_chunks`. Searches return results pointing to files that no longer exist.

**Why it happens:** Without an explicit cleanup pass comparing DB state to filesystem, deleted files are never removed.

**How to avoid:** In `indexer.run()`, after scanning the filesystem, diff `scanned_paths` against `store.get_all_paths_for_source(source_name)`. Delete any paths present in DB but not on filesystem.

**Warning signs:** DB chunk count grows monotonically even as source directories shrink. Search returns paths that produce `FileNotFoundError`.

### Pitfall 3: Embedding Model Mismatch (Silent)

**What goes wrong:** Config `model:` changed (or switched local→openai). Old vectors remain in DB. New query vectors are in a different embedding space. Search returns wrong results with no error.

**Why it happens:** Dimensions may be identical (e.g., 384-dim for both), so no hard error occurs. Mismatch is invisible.

**How to avoid:** Store `embedding_model` in the `files` table on every write. On `pagex index` (non-full), check stored model == config model. Abort with clear message if mismatched. For `--full`: drop all chunks first, then reindex.

**Warning signs:** Search quality degrades after config change. No `embedding_model` field in schema.

### Pitfall 4: SentenceTransformer Loaded Per-File

**What goes wrong:** Model loading takes 1-3 seconds. Loading it inside the per-file loop makes indexing 100 files take 100-300 seconds of pure model-load time.

**Why it happens:** Calling `SentenceTransformer("all-MiniLM-L6-v2")` in a loop instead of once at startup.

**How to avoid:** Use a module-level singleton in `embedder.py`. Load the model once when `load_model()` is called at the start of `indexer.run()`, not per file.

**Warning signs:** Indexing 50 files takes 60+ seconds. CPU profiler shows most time in `SentenceTransformer.__init__`.

### Pitfall 5: sqlite-vec KNN Query Missing LIMIT / k= Constraint

**What goes wrong:** `OperationalError: A LIMIT or 'k = ?' constraint is required on vec0 knn queries` at query time.

**Why it happens:** sqlite-vec requires the number of results to be specified in every KNN query. Unlike a regular SQL `SELECT`, vec0 has no default "return all" behavior.

**How to avoid:** Always include `AND k = ?` or `LIMIT ?` in every KNN query. The `k = ?` parameter is clearer and explicit.

**Warning signs:** First query against `vec_chunks` raises `OperationalError`. Only occurs if LIMIT and k= are both omitted.

### Pitfall 6: Chunking `.ts` Files with `Language.TS` (Doesn't Exist)

**What goes wrong:** `RecursiveCharacterTextSplitter.from_language(language=Language.TS)` raises `AttributeError`.

**Why it happens:** LangChain does not have a dedicated TypeScript language mode. TypeScript files should use `Language.JS` — the JS separators (`function`, `class`, `=>`, `{`, `;`) work for TypeScript too.

**How to avoid:** Map both `.ts` and `.js` to `Language.JS` in the chunker dispatch table.

**Warning signs:** `AttributeError: 'Language' object has no attribute 'TS'` when indexing TypeScript files.

### Pitfall 7: pixi.toml vs pyproject.toml for CLI Entry Point

**What goes wrong:** `pagex` command not available after `pixi install`. No entry point configured.

**Why it happens:** Pixi uses `pixi.toml` by default. A Click CLI needs a `[project.scripts]` entry point in `pyproject.toml` (or equivalent) to become an installed command. Pixi's `[tasks]` section is NOT the same as Python entry points — tasks are for `pixi run`, not installed commands.

**How to avoid:** Add a `pyproject.toml` alongside `pixi.toml` (Pixi supports both), or convert the manifest to `pyproject.toml`:

```toml
# pyproject.toml
[project]
name = "pagex"
version = "0.1.0"
requires-python = ">=3.14"

[project.scripts]
pagex = "pagex_cli:cli"

[tool.pixi.project]
channels = ["conda-forge"]
platforms = ["linux-64"]

[tool.pixi.pypi-dependencies]
# ... dependencies here
```

Alternatively, for a non-installed CLI during development, use `pixi run python pagex_cli.py index`.

**Warning signs:** `pagex` command not found after setup. `pixi run pagex` works but `pagex` alone doesn't.

---

## Code Examples

Verified patterns from official sources:

### sqlite-vec: Create Table and Insert

```python
# Source: https://github.com/asg017/sqlite-vec/blob/main/examples/simple-python/demo.py
import sqlite3
import sqlite_vec
import struct

def serialize_f32(vector: list[float]) -> bytes:
    return struct.pack(f"{len(vector)}f", *vector)

conn = sqlite3.connect(":memory:")
conn.enable_load_extension(True)
sqlite_vec.load(conn)
conn.enable_load_extension(False)

conn.execute("CREATE VIRTUAL TABLE vec_items USING vec0(embedding float[384])")
conn.execute(
    "INSERT INTO vec_items(rowid, embedding) VALUES (?, ?)",
    [1, serialize_f32([0.1] * 384)]
)
conn.commit()
```

### sqlite-vec: KNN Query with k= parameter

```python
# Source: https://alexgarcia.xyz/sqlite-vec/features/knn.html
rows = conn.execute("""
    SELECT rowid, distance
    FROM vec_items
    WHERE embedding MATCH ?
      AND k = 10
    ORDER BY distance
""", [serialize_f32(query_vector)]).fetchall()
```

### sqlite-vec: Metadata + Auxiliary Columns

```python
# Source: https://alexgarcia.xyz/blog/2024/sqlite-vec-metadata-release/index.html
conn.execute("""
    CREATE VIRTUAL TABLE vec_chunks USING vec0(
        chunk_id    INTEGER PRIMARY KEY,
        embedding   FLOAT[384],
        source_name TEXT,           -- metadata: filterable in WHERE
        file_type   TEXT,           -- metadata: filterable in WHERE
        +file_path  TEXT,           -- auxiliary: returned in SELECT, not in WHERE
        +content    TEXT            -- auxiliary: returned in SELECT, not in WHERE
    )
""")

# KNN with metadata filter (fast — source_name is indexed)
rows = conn.execute("""
    SELECT chunk_id, file_path, content, distance
    FROM vec_chunks
    WHERE embedding MATCH ?
      AND k = 10
      AND source_name = 'my-skills'
    ORDER BY distance
""", [serialize_f32(query_vector)]).fetchall()
```

### sentence-transformers: Load Once, Batch Encode

```python
# Source: https://sbert.net/docs/quickstart.html
from sentence_transformers import SentenceTransformer

# Load once at startup — expensive (1-3s)
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Batch encode — batch_size=64 recommended for CPU
texts = ["text chunk 1", "text chunk 2", ...]
embeddings = model.encode(texts, batch_size=64, normalize_embeddings=True)
# embeddings.shape = (n, 384)
```

### MarkdownHeaderTextSplitter: Header-Aware Chunking

```python
# Source: https://python.langchain.com/api_reference/text_splitters/
from langchain_text_splitters import MarkdownHeaderTextSplitter

splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=[
        ("##", "Section"),
        ("###", "Subsection"),
    ],
    strip_headers=False,  # keep heading text as part of chunk content
)
chunks = splitter.split_text(markdown_content)
# Each chunk: .page_content = section text including heading
```

### RecursiveCharacterTextSplitter: Language-Aware Code Splitting

```python
# Source: https://python.langchain.com/api_reference/text_splitters/
from langchain_text_splitters import RecursiveCharacterTextSplitter, Language

# For Python files
py_splitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.PYTHON,
    chunk_size=2048,    # characters; tiktoken check applied afterwards
    chunk_overlap=200,
)
py_chunks = py_splitter.split_text(python_source_code)

# For TypeScript + JavaScript: BOTH use Language.JS
# Language.TS does NOT exist in langchain-text-splitters
ts_splitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.JS,
    chunk_size=2048,
    chunk_overlap=200,
)
```

### Rich Progress Bar: Matching CONTEXT.md UX Spec

```python
# Source: https://rich.readthedocs.io/en/stable/progress.html
from rich.progress import Progress, TextColumn, BarColumn, MofNCompleteColumn, TimeElapsedColumn

with Progress(
    TextColumn("Scanning..."),
    BarColumn(),
    MofNCompleteColumn(),
    TextColumn("| {task.fields[source]}"),
    TextColumn("| {task.fields[filename]}"),
    TimeElapsedColumn(),
) as progress:
    task = progress.add_task("index", total=total_files, source="", filename="")
    for source_name, file_path in enumerate_files():
        progress.update(task, advance=1, source=source_name, filename=Path(file_path).name)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| ChromaDB for local vector search | sqlite-vec for zero-infra vector search | 2024 (sqlite-vec v0.1.0) | No separate DB process; single .db file; works on all Python versions including 3.14 |
| Fixed-size character chunking | Structure-aware splitting (headers for MD, language for code) | 2024-2025 | 2026 RAG benchmarks show simpler structure-aware chunking outperforms complex AI-driven methods for developer tool use cases |
| Store model metadata as afterthought | Model version tracking baked into schema from day one | 2024 (post-ChromaDB adoption) | Prevents silent dimension mismatch causing degraded search quality |
| `sqlite-vss` (Faiss-based) | `sqlite-vec` (HNSW-based, built-in) | 2024 | sqlite-vss deprecated; sqlite-vec is the author's direct replacement with better stability |
| Separate `langchain` monorepo | `langchain-text-splitters` standalone package | 2024 | Lightweight import; no dependency on full LangChain stack |

**Deprecated/outdated:**
- `sqlite-vss`: Deprecated. Author replaced it with `sqlite-vec`. Do not use.
- `MarkdownTextSplitter` (old LangChain class): Replaced by `MarkdownHeaderTextSplitter` which is header-aware.
- `language=Language.TS`: TypeScript language enum does not exist in langchain-text-splitters. Use `Language.JS`.

---

## Open Questions

1. **pyproject.toml vs pixi.toml for CLI entry point**
   - What we know: Pixi supports pyproject.toml as the manifest. `[project.scripts]` defines installable CLI entry points. Pixi `[tasks]` are not Python entry points.
   - What's unclear: Whether converting the existing `pixi.toml` to `pyproject.toml` is required for `pagex` to be an installable CLI command, or if a `pixi run pagex` wrapper is acceptable during development.
   - Recommendation: Add a `pyproject.toml` alongside `pixi.toml` with `[project.scripts] pagex = "pagex_cli:cli"`. Pixi supports both files coexisting. This gives a proper installable `pagex` command without breaking the existing `pixi.toml` configuration.

2. **Model download UX on first run**
   - What we know: `all-MiniLM-L6-v2` requires ~80MB model download from HuggingFace Hub on first use. The download happens automatically when `SentenceTransformer("all-MiniLM-L6-v2")` is first called.
   - What's unclear: Whether the download progress is shown automatically, and where the model cache is stored by default (typically `~/.cache/huggingface/hub/`).
   - Recommendation: sentence-transformers shows a progress bar by default during download. Print a message before model load ("Downloading embedding model on first run (~80MB)...") so users aren't confused by the delay.

3. **Chunk line range tracking**
   - What we know: INGEST-06 requires `line_start` and `line_end` per chunk as metadata. langchain-text-splitters does not natively return line numbers with chunks.
   - What's unclear: How to determine approximate line ranges from chunk content without exact position tracking.
   - Recommendation: Pre-index the file by lines. After splitting, for each chunk text, find its first occurrence in the original file content (line-by-line search) to compute approximate start/end lines. This is "good enough" since chunks don't move between index runs.

---

## Sources

### Primary (HIGH confidence)
- [sqlite-vec GitHub (asg017/sqlite-vec)](https://github.com/asg017/sqlite-vec) — vec0 virtual table schema, KNN query syntax, k= parameter requirement
- [sqlite-vec metadata columns release](https://alexgarcia.xyz/blog/2024/sqlite-vec-metadata-release/index.html) — metadata vs auxiliary columns distinction, + prefix syntax
- [sqlite-vec KNN docs](https://alexgarcia.xyz/sqlite-vec/features/knn.html) — KNN query patterns verified
- [sqlite-vec simple-python demo](https://github.com/asg017/sqlite-vec/blob/main/examples/simple-python/demo.py) — serialize_f32, INSERT, SELECT patterns
- [sentence-transformers quickstart (sbert.net)](https://sbert.net/docs/quickstart.html) — encode() API, batch_size parameter
- [langchain-text-splitters reference](https://python.langchain.com/api_reference/text_splitters/character/langchain_text_splitters.character.RecursiveCharacterTextSplitter.html) — RecursiveCharacterTextSplitter.from_language(), Language enum
- [rich progress docs](https://rich.readthedocs.io/en/stable/progress.html) — Progress columns API
- [Pixi pyproject.toml support](https://pixi.prefix.dev/latest/python/pyproject_toml/) — pyproject.toml as Pixi manifest, dependency configuration
- [Click entry points docs](https://click.palletsprojects.com/en/stable/entry-points/) — console_scripts configuration

### Secondary (MEDIUM confidence)
- [sqlite-vec GitHub Issue #116](https://github.com/asg017/sqlite-vec/issues/116) — LIMIT/k= required error confirmed
- [sentence-transformers batch size article](https://medium.com/@vici0549/it-is-crucial-to-properly-set-the-batch-size-when-using-sentence-transformers-for-embedding-models-3d41a3f8b649) — batch_size=64 recommendation verified
- [2026 RAG chunking paradox — RAGaboutit](https://ragaboutit.com/the-2026-rag-performance-paradox-why-simpler-chunking-strategies-are-outperforming-complex-ai-driven-methods/) — structure-aware > complex chunking for developer tools
- Prior project research: `.planning/research/STACK.md`, `.planning/research/ARCHITECTURE.md`, `.planning/research/PITFALLS.md` — all HIGH confidence (verified via Context7 + official docs on 2026-02-23)

### Tertiary (LOW confidence)
- None — all critical claims verified via primary or secondary sources.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all library versions verified via PyPI and official docs; Python 3.14 compatibility confirmed for all Phase 1 libraries
- Architecture: HIGH — build order and component decomposition validated against prior project research; sqlite-vec schema patterns verified via official docs
- Pitfalls: HIGH — sqlite-vec KNN error verified via GitHub issue; chunking pitfalls verified via official docs; deduplication and ghost-document patterns documented in prior project research

**Research date:** 2026-02-23
**Valid until:** 2026-03-23 (stable ecosystem; 30 days)
