# Technology Stack

**Analysis Date:** 2026-02-23

## Languages

**Primary:**
- Python 3.14.3 - Document processing, PDF tree structure generation, LLM integration

## Runtime

**Environment:**
- Python 3.14.3 via Pixi (conda-forge)

**Package Manager:**
- pip 26.0.1 (via Pixi)
- Pixi 0.1.0 - Workspace and environment management
- Lockfile: `pixi.lock` (present)

## Frameworks

**Core:**
- pageindex 0.2.5.1 - Vectorless, reasoning-based RAG framework for document tree generation

**LLM Integration:**
- openai 1.101.0 - OpenAI API client for GPT-4 integration

**Document Processing:**
- pymupdf 1.26.4 - PDF text extraction and processing
- PyPDF2 3.0.1 - PDF reading and manipulation

**Utilities:**
- pyyaml 6.0.2 - Configuration file parsing
- python-dotenv 1.1.0 - Environment variable loading
- tiktoken 0.11.0 - Token counting for OpenAI models

## Key Dependencies

**Critical:**
- openai 1.101.0 - Why it matters: Direct integration with OpenAI's GPT-4 models for tree structure generation and document analysis; blocks all LLM operations
- pageindex 0.2.5.1 - Why it matters: Core framework providing page indexing logic; wraps PDF processing and reasoning pipeline
- pymupdf 1.26.4 - Why it matters: Primary PDF text extraction using MuPDF backend; handles complex PDF layouts

**Infrastructure:**
- PyPDF2 3.0.1 - PDF parsing alternative for page count and metadata
- tiktoken 0.11.0 - Token counting for cost estimation and context window management
- pyyaml 6.0.2 - Configuration schema loading from `pageindex/config.yaml`
- python-dotenv 1.1.0 - Loads `.env` for API credentials

## Configuration

**Environment:**
- `.env` file (git-ignored) - Contains `CHATGPT_API_KEY` and `PAGEINDEX_API_KEY`
- `pageindex/config.yaml` - Default configuration for PDF processing parameters
- Environment variable: `CHATGPT_API_KEY` - OpenAI API key (required)
- Environment variable: `PAGEINDEX_API_KEY` - Optional PageIndex service key

**Build:**
- `pixi.toml` - Workspace definition and Pixi configuration
- `pixi.lock` - Locked dependency versions for reproducible environments
- `requirements.txt` - Direct pip dependencies

## Platform Requirements

**Development:**
- Python 3.14.3
- Pixi for environment management (optional; can use pip directly)
- OpenAI API key (`CHATGPT_API_KEY`)
- Linux-64 platform (pixi.lock specifies linux-64)

**Production:**
- Python 3.14.3 runtime
- Network access to OpenAI API endpoints (api.openai.com)
- Optional: PageIndex API access (if using PAGEINDEX_API_KEY)

---

*Stack analysis: 2026-02-23*
