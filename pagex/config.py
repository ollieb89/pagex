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
