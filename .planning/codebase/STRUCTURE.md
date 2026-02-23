# Codebase Structure

**Analysis Date:** 2026-02-23

## Directory Layout

```
pagex/
├── pageindex/                    # Core module: LLM-based document parsing
│   ├── __init__.py              # Package exports (page_index, md_to_tree)
│   ├── page_index.py            # Main PDF processing pipeline (~1140 LOC)
│   ├── page_index_md.py         # Markdown processing pipeline
│   ├── utils.py                 # Shared utilities, LLM API, helpers (~700+ LOC)
│   └── config.yaml              # Configuration defaults (model, limits, flags)
├── run_pageindex.py             # CLI entry point (~130 LOC)
├── tests/                        # Test artifacts and example files
│   ├── pdfs/                    # Sample PDF documents
│   ├── results/                 # Generated tree structure outputs (.json)
│   └── tutorials/               # Tutorial notebooks
├── cookbook/                     # Example recipes and workflows
├── requirements.txt              # Python dependencies (openai, pymupdf, etc.)
├── pixi.toml                    # Pixi environment config (conda-style)
├── pixi.lock                    # Pixi lockfile with exact versions
├── README.md                     # Project documentation
├── LICENSE                       # Project license
└── CHANGELOG.md                  # Version history
```

## Directory Purposes

**`pageindex/`:**
- Purpose: Core PageIndex module containing all document parsing logic
- Contains: PDF/Markdown processors, LLM integration, utilities, configuration
- Key files:
  - `page_index.py`: Main PDF processing orchestrator
  - `page_index_md.py`: Markdown-specific tree extraction
  - `utils.py`: Shared helpers (LLM API, JSON parsing, tree manipulation)

**`tests/`:**
- Purpose: Store test documents and generated outputs
- Contains: Sample PDFs in `pdfs/`, their corresponding JSON tree structures in `results/`
- Note: Contains artifacts only; no automated test code (tests are manual/integration)

**`cookbook/`:**
- Purpose: Example recipes and usage tutorials
- Contains: Jupyter notebooks demonstrating PageIndex workflows
- Usage: Reference material for consumers

## Key File Locations

**Entry Points:**
- `run_pageindex.py`: CLI interface - parse arguments, validate files, invoke core processor
- `pageindex/__init__.py`: Python API - exports `page_index()` and `md_to_tree()`

**Configuration:**
- `pageindex/config.yaml`: Default settings for model, page limits, feature flags
  - `model`: Default LLM (gpt-4o-2024-11-20)
  - `toc_check_page_num`: Pages to scan for TOC (default: 20)
  - `max_page_num_each_node`: Max pages per tree node (default: 10)
  - `max_token_num_each_node`: Max tokens per node (default: 20000)
  - `if_add_node_id`, `if_add_node_summary`, etc.: Feature flags

**Core Logic:**
- `pageindex/page_index.py`: PDF processing pipeline
  - TOC detection: `check_toc()`, `find_toc_pages()`, `toc_extractor()`
  - Structure extraction: `toc_transformer()`, `toc_index_extractor()`, `generate_toc_init()`, `generate_toc_continue()`
  - Validation & fixing: `verify_toc()`, `fix_incorrect_toc()`, `check_title_appearance()`
  - Tree assembly: `tree_parser()`, `post_processing()`, `process_large_node_recursively()`
  - Metadata: `page_index_main()`, `page_index()`

- `pageindex/page_index_md.py`: Markdown processing pipeline
  - Extraction: `extract_nodes_from_markdown()`, `extract_node_text_content()`
  - Token tracking: `update_node_list_with_text_token_count()`
  - Optimization: `tree_thinning_for_index()` (optional node merging)
  - Tree building: `build_tree_from_nodes()`
  - Summaries: `generate_summaries_for_structure_md()`
  - Main entry: `md_to_tree()` (async)

**Utilities & Infrastructure:**
- `pageindex/utils.py`: Shared utilities (~700 LOC)
  - LLM API: `ChatGPT_API()`, `ChatGPT_API_async()`, `ChatGPT_API_with_finish_reason()`
  - PDF extraction: `get_page_tokens()`, `extract_text_from_pdf()`, `get_text_of_pages()`
  - Tree manipulation: `list_to_tree()`, `structure_to_list()`, `get_leaf_nodes()`, `post_processing()`
  - JSON handling: `extract_json()`, `convert_physical_index_to_int()`, `add_node_text()`
  - Configuration: `ConfigLoader` class
  - Logging: `JsonLogger` class
  - Token counting: `count_tokens()`

**Testing & Examples:**
- `tests/pdfs/`: Sample PDF documents for testing
  - Examples: `four-lectures.pdf`, `2023-annual-report.pdf`, `PRML_structure.json`, etc.
- `tests/results/`: Generated tree structures in JSON format
  - Format: `{document_name}_structure.json`

## Naming Conventions

**Files:**
- Module files: lowercase with underscores (`page_index.py`, `page_index_md.py`)
- Entry points: lowercase with underscores (`run_pageindex.py`)
- Configuration: lowercase with extension (`config.yaml`)
- Test outputs: `{document_name}_structure.json`

**Functions:**
- Synchronous processing: lowercase with underscores (`check_toc()`, `toc_transformer()`)
- Async functions: same pattern, explicitly `async def` (`meta_processor()`, `verify_toc()`, `md_to_tree()`)
- API functions: lowercase (`page_index()`, `page_index_main()`)
- Helper functions: descriptive names (`extract_json()`, `convert_physical_index_to_int()`)

**Variables:**
- Local variables: lowercase with underscores (`page_list`, `toc_content`, `physical_index`)
- Configuration objects: camelCase for named properties or snake_case for dict keys
- Data structures: Descriptive names with type hints where applicable
  - `toc_with_page_number`: List of structure items with pages
  - `page_list`: List of tuples `(text, token_count)`
  - `node_list`: List of node dictionaries with title/level/text

**Classes:**
- PascalCase: `JsonLogger`, `ConfigLoader`

## Where to Add New Code

**New PDF Processing Feature:**
- Primary code: `pageindex/page_index.py`
- If adding new LLM prompts: Create new function in same file or refactor into prompts module
- Tests: Test manually with sample PDFs in `tests/pdfs/`
- Example: Adding new validation strategy would go near `verify_toc()` and `fix_incorrect_toc()`

**New Markdown Processing Feature:**
- Primary code: `pageindex/page_index_md.py`
- If new async operation: Follow pattern in `generate_summaries_for_structure_md()`
- Integration: Update `md_to_tree()` function to call new logic
- Example: Adding header metadata extraction would extend `extract_nodes_from_markdown()`

**New Utility/Helper:**
- Location: `pageindex/utils.py`
- Pattern: Add function at module level or add method to `JsonLogger`/`ConfigLoader` as appropriate
- Scope: Utilities should be reusable by both PDF and Markdown processors
- Example: New JSON transformation would go near `extract_json()` or `post_processing()`

**New LLM Integration:**
- Primary code: `pageindex/utils.py` (LLM API layer)
- Pattern: Add new wrapper around `openai.OpenAI()` or `openai.AsyncOpenAI()`
- Retry logic: Follow existing 10-retry pattern with 1-second delays
- Example: Adding streaming support would extend `ChatGPT_API_async()`

**New CLI Argument:**
- Primary code: `run_pageindex.py`
- Pattern: Add `parser.add_argument()` call, handle in conditional branches
- Configuration: Merge into config via `ConfigLoader` or pass directly to processor
- Example: New `--output-format` argument would be parsed and used before JSON dump

**New Configuration Setting:**
- Primary code: `pageindex/config.yaml` and `pageindex/utils.py`
- Pattern: Add key/value to YAML, update `ConfigLoader._validate_keys()` if needed
- Usage: Access via config object: `opt.new_setting`
- Example: Adding `if_add_custom_field: "no"` to config.yaml

**New Data Transformation:**
- Primary code: `pageindex/utils.py`
- Pattern: Add function near similar transformations (`clean_structure_post()`, `remove_fields()`)
- Naming: Describe transformation clearly (`add_field_x()`, `remove_field_y()`, `convert_x_to_y()`)
- Example: Custom field removal would follow pattern of `remove_structure_text()`

## Special Directories

**`logs/`:**
- Purpose: Generated JSON logs from runs
- Generated: Yes (created at runtime by `JsonLogger`)
- Committed: No (should be in .gitignore)
- Format: `{pdf_name}_{timestamp}.json` containing structured log entries

**`results/`:**
- Purpose: Generated tree structure outputs
- Generated: Yes (CLI writes here by default)
- Committed: No (sample results are in `tests/results/` for reference)
- Format: JSON files with hierarchical tree structure

**`.pixi/`:**
- Purpose: Pixi environment directory with cached dependencies
- Generated: Yes (created by pixi during environment setup)
- Committed: No (in .gitignore)
- Content: Python packages and tools

## File Size & Complexity Guide

Key files by size and complexity:

- `pageindex/page_index.py` (~1140 LOC): **Large, core complexity**
  - Main PDF processing pipeline with 30+ functions
  - Keep functions under 100 LOC; current functions range 20-200 LOC
  - Consider refactoring if new major feature added

- `pageindex/utils.py` (~700+ LOC): **Large, moderate complexity**
  - Shared utilities across modules
  - Well-organized into logical sections (API, PDF, Tree, Config, Logger)
  - Keep this file as the central utility hub

- `pageindex/page_index_md.py`: **Moderate size**
  - Markdown-specific logic, follows similar patterns to PDF processor
  - Can be extended with new markdown transformations

- `run_pageindex.py` (~130 LOC): **Small, simple**
  - CLI wrapper only; business logic should stay in pageindex module
  - Keep argument parsing minimal

## Import Structure

**Top-level imports (what gets exported):**
- `pageindex/__init__.py`: Exports `page_index`, `config`, `md_to_tree`
- Usage: `from pageindex import page_index` or `from pageindex import md_to_tree`

**Module dependencies:**
- `page_index.py` imports from: `utils`, `concurrent.futures`, `asyncio`, standard library
- `page_index_md.py` imports from: `utils`, `asyncio`, `re`, standard library
- `run_pageindex.py` imports from: `pageindex` module (via star import), standard library
- `utils.py` imports from: External (openai, tiktoken, pymupdf, PyYAML, etc.)

**External dependencies:**
- OpenAI API: `openai` (v1.101.0)
- PDF parsing: `PyPDF2` (v3.0.1), `pymupdf` (v1.26.4)
- Token counting: `tiktoken`
- Configuration: `PyYAML` (v6.0.2)
- Environment: `python-dotenv` (v1.1.0)

See `requirements.txt` for full dependency list.
