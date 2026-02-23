# Testing Patterns

**Analysis Date:** 2026-02-23

## Test Framework

**Runner:**
- No test framework detected (pytest, unittest, vitest not installed)
- No test runner configuration present

**Assertion Library:**
- Not applicable - no testing framework in use

**Run Commands:**
- No test commands available
- Project uses manual testing and example notebooks

## Test File Organization

**Location:**
- Tests directory exists at `/home/ollie/Development/Tools/openclaw/extens/pagex/tests/` but appears to contain only test data (PDFs)
- No test code files (*.py test files) present in codebase
- No `test_*.py` or `*_test.py` files detected

**Naming:**
- Not applicable - no test files

**Structure:**
```
tests/
├── pdfs/          # Test PDF files
└── results/       # Expected output results
```

## Test Structure

**No tests are currently implemented.**

The codebase lacks unit tests. Testing appears to be manual via:
- Example notebooks in `cookbook/` directory (Jupyter notebooks for demonstration)
- Direct CLI invocation with test files in `tests/pdfs/`

## Mocking

**Framework:**
- Not applicable - no testing framework

**Patterns:**
- No mocking infrastructure present
- No fixtures or test doubles

**What to Mock (guidance for future tests):**
- OpenAI API calls: High latency, variable costs, non-deterministic
- PDF file I/O: Use in-memory BytesIO for reproducible tests
- External dependencies should be mocked (openai client)

**What NOT to Mock:**
- Core parsing logic (extract_json, extract_nodes_from_markdown)
- Data transformation utilities
- File path operations (can use temp directories)

## Fixtures and Factories

**Test Data:**
- Test PDFs stored in `tests/pdfs/` directory
- Expected results stored in `tests/results/` directory
- No Python test fixtures or factory functions

**Location:**
- PDFs: `/home/ollie/Development/Tools/openclaw/extens/pagex/tests/pdfs/`
- Results: `/home/ollie/Development/Tools/openclaw/extens/pagex/tests/results/`

## Coverage

**Requirements:**
- No coverage requirements enforced
- No coverage measurement tools installed
- No coverage configuration

**View Coverage:**
- Not applicable

## Test Types

**Unit Tests:**
- None implemented
- Would test individual functions in isolation:
  - `extract_json()` - JSON parsing with various malformed inputs
  - `count_tokens()` - Token counting accuracy
  - `extract_nodes_from_markdown()` - Markdown header extraction
  - `list_to_tree()` - Data structure transformation
  - Utility functions in `utils.py`

**Integration Tests:**
- None implemented
- Would test workflows with real file I/O:
  - PDF text extraction end-to-end
  - Markdown parsing end-to-end
  - Full `page_index_main()` pipeline with sample PDFs

**E2E Tests:**
- Not applicable - no automated E2E framework
- Manual testing done via CLI:
  ```bash
  python run_pageindex.py --pdf_path test.pdf --model gpt-4o-2024-11-20
  ```
- Jupyter notebooks in `cookbook/` serve as interactive E2E demonstrations

## Common Patterns

**Async Testing:**
- Async functions used heavily (ChatGPT_API_async, check_title_appearance_in_start_concurrent)
- No async test framework or utilities present
- Would require pytest-asyncio for testing

**Error Testing:**
- No error test cases implemented
- Potential error scenarios that should be tested:
  - Missing PDF file
  - Malformed JSON from API
  - Empty PDF with no text
  - Invalid markdown with malformed headers
  - API timeout/rate limiting
  - Token counting failures

**Manual Testing Approach:**
- Use Jupyter notebooks as executable documentation:
  - `cookbook/pageindex_RAG_simple.ipynb` - Simple RAG example
  - `cookbook/vision_RAG_pageindex.ipynb` - Vision RAG example
  - `cookbook/agentic_retrieval.ipynb` - Agentic retrieval patterns
- Run CLI with test PDFs and verify output structure

## Testing Recommendations

**Add Testing Framework:**
1. Install pytest: `pip install pytest pytest-asyncio`
2. Create test directory structure:
   ```
   tests/
   ├── unit/
   │   ├── test_utils.py
   │   ├── test_json_parsing.py
   │   └── test_markdown_parsing.py
   ├── integration/
   │   ├── test_pdf_processing.py
   │   └── test_markdown_processing.py
   └── fixtures/
       ├── sample.pdf
       └── sample.md
   ```

**Test Pattern for Async Functions:**
```python
import pytest

@pytest.mark.asyncio
async def test_check_title_appearance():
    # Test with mocked API response
    result = await check_title_appearance(
        item={'title': 'Test', 'physical_index': 1},
        page_list=[('text', 100)],
        model='gpt-4o-2024-11-20'
    )
    assert 'list_index' in result
    assert 'answer' in result
```

**Test Pattern for API Integration:**
```python
from unittest.mock import patch, AsyncMock

@pytest.mark.asyncio
async def test_chatgpt_api_async_with_mock():
    with patch('openai.AsyncOpenAI.chat.completions.create') as mock_create:
        mock_create.return_value = AsyncMock(
            choices=[AsyncMock(message=AsyncMock(content='{"test": "response"}'))]
        )
        response = await ChatGPT_API_async(model='gpt-4o', prompt='test')
        assert 'test' in response
```

---

*Testing analysis: 2026-02-23*
