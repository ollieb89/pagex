# External Integrations

**Analysis Date:** 2026-02-23

## APIs & External Services

**LLM API:**
- OpenAI - GPT-4 model for reasoning-based document tree generation
  - SDK/Client: `openai==1.101.0`
  - Auth: `CHATGPT_API_KEY` environment variable
  - Default model: `gpt-4o-2024-11-20` (configurable)
  - Endpoints: OpenAI Chat Completions API (v1/chat/completions)
  - Usage: Tree structure generation, document summarization, reasoning-based retrieval

**PageIndex Cloud Service (Optional):**
- PageIndex API - Managed service for tree structure generation
  - SDK/Client: Built-in; requests library via openai SDK
  - Auth: `PAGEINDEX_API_KEY` environment variable (optional)
  - Usage: Alternative to self-hosted processing

## Data Storage

**Databases:**
- Not used - Stateless processing

**File Storage:**
- Local filesystem only
  - Input: PDF files (via `--pdf_path`) or Markdown files (via `--md_path`)
  - Output: JSON tree structure saved to `./results/{filename}_structure.json`
  - Configuration: `pageindex/config.yaml`

**Caching:**
- None - Request-response pattern for each document

## Authentication & Identity

**Auth Provider:**
- OpenAI API keys
  - Implementation: Direct API key authentication via `Authorization: Bearer {CHATGPT_API_KEY}` header
  - Source: `.env` file (development) or environment variables (production)
  - Key name: `CHATGPT_API_KEY`

## Monitoring & Observability

**Error Tracking:**
- None - Built-in logging only

**Logs:**
- Python logging module with custom `JsonLogger` class (`pageindex/utils.py`)
  - Output format: JSON-structured logs
  - Log levels: info, error, debug, exception
  - Log file: Generated as needed during processing

## CI/CD & Deployment

**Hosting:**
- Self-hosted only (no cloud deployment) - Local Python script execution

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars:**
- `CHATGPT_API_KEY` - OpenAI API key (mandatory for GPT-4 operations)

**Optional env vars:**
- `PAGEINDEX_API_KEY` - For PageIndex cloud service (not currently used in code)

**Secrets location:**
- `.env` file (git-ignored) for local development
- Environment variables for production/deployment
- System-wide: `~/.openclaw/.env` (referenced in CLAUDE.md context)

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

## API Request/Response Patterns

**OpenAI Chat Completions:**
- Endpoint: `https://api.openai.com/v1/chat/completions`
- Method: POST
- Headers: `Authorization: Bearer {CHATGPT_API_KEY}`, `Content-Type: application/json`
- Request format: `{"model": "gpt-4o-2024-11-20", "messages": [...], "temperature": 0}`
- Response format: JSON with `choices[0].message.content` containing LLM response
- Retry policy: Up to 10 retries with 1-second delays between attempts (`pageindex/utils.py:29-57`)
- Async support: `ChatGPT_API_async()` for concurrent markdown processing

## Rate Limiting

- Exponential backoff: 1-second delay between retries up to 10 attempts
- No explicit rate limiting configuration; relies on OpenAI API rate limits

## Dependencies with External Integration

**pymupdf 1.26.4:**
- Purpose: PDF text extraction using MuPDF backend
- External? No, but requires system libraries (libmupdf)
- Usage: `extract_text_from_pdf()`, `get_text_of_pages()` functions

**tiktoken 0.11.0:**
- Purpose: Token counting for cost estimation and context validation
- External? Yes - OpenAI's tokenizer, but self-contained in package
- Usage: `count_tokens()` function for all model variants

---

*Integration audit: 2026-02-23*
