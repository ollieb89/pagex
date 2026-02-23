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
