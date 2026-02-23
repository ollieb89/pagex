# PageX — Agent Library Indexer

## What This Is

PageX is a semantic search engine for AI agent libraries. It indexes agent skills, workflows, prompts, and code across your local collection of cloned repos and arbitrary directories, then makes them queryable via CLI, MCP server (for Claude Code integration), and Python API. When building a new agent or workflow, you query the index to surface relevant files instantly.

## Core Value

Finding the right existing file, pattern, or skill in seconds — so you build on what you have instead of reinventing it.

## Requirements

### Validated

- ✓ PDF document tree extraction with LLM-based structure analysis — existing
- ✓ Markdown document tree extraction (header-based with LLM thinning) — existing
- ✓ CLI entry point (`run_pageindex.py`) — existing
- ✓ Python API exports via `pageindex/__init__.py` — existing
- ✓ OpenAI API integration for LLM reasoning — existing
- ✓ Configuration management via `pageindex/config.yaml` + `.env` — existing

### Active

- [ ] Vector/RAG indexing pipeline for agent files (embed + store)
- [ ] Multi-source ingestion: local skills/agents, cloned repos, arbitrary directories
- [ ] File type support: .md, .ts, .js, .json, .yaml, .py
- [ ] Configurable source paths (which dirs to index)
- [ ] Manual re-index command (`pagex index`)
- [ ] CLI query interface with snippet results
- [ ] MCP server returning full file content for Claude Code
- [ ] Python API returning structured metadata (path, type, summary, score)
- [ ] Vector database backend (TBD — research phase)
- [ ] Result format configurable per access pattern

### Out of Scope

- File watching / auto-reindex on change — manual re-index is sufficient for now
- Cloud sync / sharing index across machines — local-only for v1
- Web UI — CLI + MCP covers all use cases

## Context

This project already has a Python-based document processing core (`pageindex/`) that uses LLM reasoning to extract tree structure from PDFs and Markdown. That existing pipeline is complementary — it could power rich chunking/summarization during indexing.

The working directory is an OpenClaw extension (`extensions/pagex/`), suggesting it may eventually integrate with OpenClaw as a channel plugin, but v1 is standalone.

Key unknowns resolved by research:
- Vector DB choice: sqlite-vec (zero infra) vs ChromaDB vs Qdrant vs pgvector/Neon
- Embedding model: local (sentence-transformers) vs OpenAI text-embedding-3-small
- MCP server framework: how to expose as a Claude Code MCP tool

## Constraints

- **Runtime**: Python 3.14 + Pixi environment management
- **Existing code**: Build on `pageindex/` core, don't rewrite it
- **Local-first**: No required cloud services for v1 (DB backend TBD)
- **LLM costs**: Minimize unnecessary OpenAI calls; embedding should be cheap/local if possible

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Vector DB backend | Multiple viable options — research needed | — Pending |
| Embedding model | Cost vs quality vs latency tradeoff | — Pending |
| MCP server framework | Need to match Claude Code's expected protocol | — Pending |

---
*Last updated: 2026-02-23 after initialization*
