# Phase 1 Foundation Indexing Pipeline Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Set up the Pixi/Python environment with Phase 1 dependencies and implement the typed config loading layer.

**Architecture:** Implements a two-level configuration resolution (local first, global fallback) using typed `Config` and `Source` dataclasses. This establishes the foundation all other components depend on.

**Tech Stack:** Python 3.12, Pixi, Hatchling, PyYAML, Pytest

---

### Task 1: Environment Setup and Project Metadata

**Files:**
- Modify: `pixi.toml`
- Create: `pyproject.toml`

**Step 1: Write the failing import verification test**

Create a temporary script to test imports, `test_imports.py`:
```python
import sqlite_vec
import sentence_transformers
import langchain_text_splitters
import click
import rich
import yaml
import tiktoken
import openai

print("All imports OK")
```

**Step 2: Run verification test to verify it fails**

Run: `pixi run python test_imports.py`
Expected: FAIL with ModuleNotFoundError.

**Step 3: Implement environment and metadata files**

Update `pixi.toml` to add dependencies:
```toml
[pypi-dependencies]
pageindex = ">=0.2.5.1, <0.3"
sqlite-vec = ">=0.1.6,<0.2"
sentence-transformers = ">=5.2,<6"
langchain-text-splitters = ">=0.3,<0.4"
click = ">=8.1,<9"
rich = ">=13.0"
pyyaml = ">=6.0,<7"
tiktoken = ">=0.11,<1"
openai = ">=1.0,<2"
pytest = ">=8.0.0"
```

Create `pyproject.toml`:
```toml
[project]
name = "pagex"
version = "0.1.0"
description = "Local agent file library indexer"
requires-python = ">=3.14"
dependencies = []

[project.scripts]
pagex = "pagex_cli:cli"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Run installation:
```bash
pixi install
```

**Step 4: Run verification test to verify it passes**

Run: `pixi run python test_imports.py`
Expected: PASS with "All imports OK".

**Step 5: Clean up and Commit**

```bash
rm test_imports.py
git add pixi.toml pyproject.toml
git commit -m "chore: setup pixi environment and pyproject.toml"
```

### Task 2: Config Layer Implementation

**Files:**
- Create: `pagex/__init__.py`
- Create: `pagex/config.py`
- Create: `pagex.yaml`
- Create: `tests/test_config.py`

**Step 1: Write the failing test**

Create `tests/test_config.py`:
```python
import tempfile
import pytest
from pathlib import Path
from pagex.config import load, Config, Source, DB_PATH

def test_db_path_is_fixed():
    assert str(DB_PATH).endswith(".pagex/pagex.db")

def test_load_from_local_yaml():
    with tempfile.TemporaryDirectory() as d:
        cfg_file = Path(d) / "pagex.yaml"
        cfg_file.write_text("""
model: sentence-transformers/all-MiniLM-L6-v2
sources:
  my-skills:
    path: /tmp
""")
        cfg = load(cwd=Path(d))
        assert isinstance(cfg, Config)
        assert "my-skills" in cfg.sources
        assert isinstance(cfg.sources["my-skills"], Source)
        assert cfg.model == "sentence-transformers/all-MiniLM-L6-v2"

def test_missing_config_raises():
    with pytest.raises(FileNotFoundError):
        load(cwd=Path("/tmp/nonexistent_pagex_dir_12345"))
```

**Step 2: Run test to verify it fails**

Run: `pixi run pytest tests/test_config.py -v`
Expected: FAIL since `pagex.config` does not exist.

**Step 3: Write minimal implementation**

Create `pagex/__init__.py`:
```python
"""PageX — local agent file library indexer."""
```

Create `pagex/config.py`:
```python
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import yaml

DB_PATH = Path.home() / ".pagex" / "pagex.db"

DEFAULT_TYPES = [".md", ".py", ".ts", ".js", ".json", ".yaml"]
DEFAULT_EXCLUDE = [
    "node_modules", ".git", "__pycache__", "dist", ".venv",
    "*.pyc", ".tox", "build", "*.egg-info", ".mypy_cache",
]

@dataclass
class Source:
    name: str
    path: Path
    types: list[str] | None = None

@dataclass
class Config:
    sources: dict[str, Source]
    model: str = "sentence-transformers/all-MiniLM-L6-v2"
    default_types: list[str] = field(default_factory=lambda: list(DEFAULT_TYPES))
    exclude: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDE))

def load(cwd: Path | None = None) -> Config:
    candidates = [
        (cwd or Path.cwd()) / "pagex.yaml",
        Path.home() / ".pagex" / "pagex.yaml",
    ]
    for candidate in candidates:
        if candidate.exists():
            return _parse(candidate)
    raise FileNotFoundError(
        "No pagex.yaml found in current directory or ~/.pagex/. "
        "Create one with at least one 'sources:' entry."
    )

def _parse(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text())
    sources_raw = raw.get("sources", {})
    sources = {
        name: Source(
            name=name,
            path=Path(spec["path"]).expanduser().resolve(),
            types=spec.get("types"),
        )
        for name, spec in sources_raw.items()
    }
    return Config(
        sources=sources,
        model=raw.get("model", "sentence-transformers/all-MiniLM-L6-v2"),
        default_types=raw.get("default_types", list(DEFAULT_TYPES)),
        exclude=raw.get("exclude", list(DEFAULT_EXCLUDE)),
    )
```

Create example `pagex.yaml`:
```yaml
# PageX configuration — https://github.com/pagex
model: sentence-transformers/all-MiniLM-L6-v2

default_types:
  - .md
  - .py
  - .ts
  - .js
  - .json
  - .yaml

exclude:
  - node_modules
  - .git
  - __pycache__
  - dist
  - .venv
  - "*.pyc"

sources:
  example-source:
    path: ~/path/to/your/agent-files
```

**Step 4: Run test to verify it passes**

Run: `pixi run pytest tests/test_config.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add pagex/ tests/ pagex.yaml
git commit -m "feat: implement config loading and typed dataclasses"
```
