# Coding Conventions

**Analysis Date:** 2026-02-23

## Naming Patterns

**Files:**
- Snake case for all Python modules: `page_index.py`, `page_index_md.py`, `utils.py`
- Config files use dot notation: `config.yaml`

**Functions:**
- Snake case for all function names: `check_title_appearance()`, `extract_json()`, `ChatGPT_API_async()`
- Async functions prefixed with context: `check_title_appearance()`, `ChatGPT_API_async()`, `generate_node_summary()`
- Helper/internal functions use descriptive names with verbs: `extract_`, `check_`, `transform_`, `generate_`, `process_`, `format_`

**Variables:**
- Snake case: `page_list`, `page_number`, `pdf_path`, `api_key`, `model`
- Boolean flags use `if_` prefix: `if_add_node_id`, `if_add_node_summary`, `if_add_doc_description`, `if_add_node_text`, `if_complete`
- Loop variables use abbreviated names: `i`, `item`, `node`, `section`, `result`, `response`
- Constants in module-level capitalized: `CHATGPT_API_KEY`

**Types & Classes:**
- PascalCase for class names: `JsonLogger`, `ConfigLoader`
- Dictionary keys use snake_case: `physical_index`, `list_index`, `node_id`, `start_index`, `end_index`

## Code Style

**Formatting:**
- No explicit formatter detected (not using black, autopep8, or ruff)
- Mixed line spacing observed (multiple blank lines between functions)
- Indentation: 4 spaces consistently
- No configured linting tool (no eslint/flake8/pylint config)

**Linting:**
- No linting configuration detected
- Code follows general Python conventions but without enforced style rules

## Import Organization

**Order:**
1. Standard library imports (os, json, copy, math, re, asyncio, logging, datetime, time)
2. Third-party imports (openai, PyPDF2, pymupdf, tiktoken, yaml, dotenv)
3. Local imports (relative imports from `.utils`, `from .page_index_md import`, wildcard imports)

**Pattern:**
```python
import os
import json
import copy
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

# Third-party
import openai
import PyPDF2
import pymupdf
import tiktoken
from dotenv import load_dotenv

# Local
from .utils import *
from .page_index_md import md_to_tree
```

**Wildcard Imports:**
- Wildcard imports used extensively: `from .utils import *` in `pageindex/page_index.py` and `pageindex/page_index_md.py`
- Indicates coupling between modules where utilities are central

**Duplicated Imports:**
- Occasional redundant imports observed: `import os` appears twice in `page_index.py` lines 1 and 8

## Error Handling

**Patterns:**
- Try-except blocks used for API calls with retry logic (10 max retries)
- Exception handling in JSON parsing with fallback behavior (`extract_json()` returns `{}` on error)
- Try-except for import fallbacks: `try: from .utils import *` except `from utils import *` (relative vs absolute)
- API retry pattern: `for i in range(max_retries)` with `time.sleep(1)` between attempts
- Bare `except` clauses in some places: `except Exception as e` and bare `except:` without logging

**Error Messages:**
- Errors logged but not always propagated: `logging.error()` used, then `return "Error"` string
- Missing exception re-raise in most places (swallows exceptions)

## Logging

**Framework:** `logging` module (Python standard library)

**Patterns:**
- Direct `logging.error()` calls for API failures
- `logger` parameter passed through async functions for contextual logging
- `JsonLogger` class in `utils.py` for JSON-formatted logging to files
- Logger writes to `./logs/` directory with timestamped filenames: `{pdf_name}_{timestamp}.json`
- Methods: `logger.info()`, `logger.error()`, `logger.debug()`, `logger.exception()`

**Usage:**
```python
if logger:
    logger.info(f"Response: {response}")

logging.error(f"Error: {e}")
```

## Comments

**When to Comment:**
- Section headers with dashes: `################### check title in page #########################################################`
- Inline explanations for non-obvious logic (token conversion, cleanup operations)
- No docstrings observed in any functions
- Sparse commenting overall - code relies on function names for clarity

**Docstring/Comments:**
- No docstrings detected (no triple-quoted documentation)
- Comments use `#` with descriptive intent rather than "why" explanations
- Complex operations documented inline: `# Replace Python None with JSON null`

## Function Design

**Size:**
- Functions range from ~10 lines to 150+ lines
- No apparent strict size limit enforced
- Larger functions like `page_index_main()` and `process_toc_with_page_numbers()` handle multiple responsibilities

**Parameters:**
- Pattern uses positional + optional keyword args: `def extract_text_from_pdf(pdf_path):`
- Model and logger passed as optional params: `model=None`, `logger=None`
- Config passed as SimpleNamespace object: `opt` parameter with attribute access: `opt.model`, `opt.toc_check_page_num`

**Return Values:**
- Dictionaries for structured responses: `{'list_index': ..., 'answer': ..., 'title': ..., 'page_number': ...}`
- Nested lists/dicts for tree structures
- Strings for single outputs: `return response` or `return "Error"`
- Lists for collections: `return page_list`

## Module Design

**Exports:**
- Barrel file pattern in `__init__.py`: `from .page_index import *` and `from .page_index_md import md_to_tree`
- Utils module is central dependency imported via wildcard in main modules
- Public API exposed at package level

**Coupling:**
- High coupling: wildcard imports create implicit dependencies
- Circular dependencies possible with relative imports
- Utils serves as shared foundation for all modules

**Module Responsibilities:**
- `utils.py`: Utilities for PDF/MD parsing, API calls, token counting, JSON extraction, logging, data transformation
- `page_index.py`: Main PDF processing pipeline - TOC detection, page indexing, structure generation
- `page_index_md.py`: Markdown processing - header extraction, tree generation, summarization
- `run_pageindex.py`: CLI entry point and argument parsing

---

*Convention analysis: 2026-02-23*
