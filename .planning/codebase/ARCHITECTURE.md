# Architecture

**Analysis Date:** 2026-02-23

## Pattern Overview

**Overall:** LLM-driven document structure extraction via tree-based reasoning

**Key Characteristics:**
- Hierarchical decomposition of unstructured documents into semantic trees
- Multi-stage LLM reasoning pipeline for table-of-contents detection and validation
- Async/concurrent processing for efficiency with large documents
- Dual PDF/Markdown input support with specialized processing paths
- Tree-based organization preserving document hierarchy (no chunking)

## Layers

**PDF/Markdown Input Layer:**
- Purpose: Load and tokenize documents into page-based representations
- Location: `pageindex/utils.py` (functions: `get_page_tokens()`, `extract_nodes_from_markdown()`)
- Contains: Document parsers (PyMuPDF, PyPDF2), text extraction, token counting
- Depends on: OpenAI tiktoken for token counting; PyPDF2, pymupdf for PDF parsing
- Used by: Core processing layer

**LLM Interaction Layer:**
- Purpose: Manage all communication with OpenAI API for reasoning tasks
- Location: `pageindex/utils.py` (functions: `ChatGPT_API()`, `ChatGPT_API_async()`, `ChatGPT_API_with_finish_reason()`)
- Contains: Synchronous/asynchronous API calls with retry logic (10 retries), token counting, response parsing
- Depends on: openai library (v1.101.0), async/await patterns
- Used by: Core processing, validation, and summary generation layers

**Core Processing Layer:**
- Purpose: Extract document structure through multi-stage reasoning pipeline
- Location: `pageindex/page_index.py` (primary orchestrator)
- Contains: TOC detection, transformation, physical index extraction, and recursive tree building
- Depends on: LLM interaction layer, utility functions
- Used by: Main entry point

**Markdown-Specific Processing:**
- Purpose: Extract structure from markdown documents (alternative to PDF processing)
- Location: `pageindex/page_index_md.py`
- Contains: Header parsing, tree building, optional tree thinning, summary generation
- Depends on: Utils layer, LLM interaction layer
- Used by: Main entry point via `md_to_tree()` async function

**Configuration & Utilities Layer:**
- Purpose: Shared helper functions, configuration management, data transformations
- Location: `pageindex/utils.py` (ConfigLoader class, helper functions)
- Contains: JSON parsing, tree manipulation, text field management, logging
- Depends on: yaml for config loading, PyYAML (v6.0.2)
- Used by: All layers

**Entry Points:**
- Purpose: CLI interface and programmatic API exposure
- Location: `run_pageindex.py` (CLI), `pageindex/__init__.py` (API exports)
- Contains: Argument parsing, file validation, output formatting
- Depends on: Core processing layer, configuration loader
- Used by: External consumers (CLI or Python import)

## Data Flow

**PDF Processing Pipeline:**

1. `run_pageindex.py` → Parse arguments, validate PDF file path
2. `get_page_tokens()` → Extract text/tokens from each page using PyMuPDF or PyPDF2
3. `check_toc()` → Detect if document contains table of contents
   - `find_toc_pages()` → Identify pages containing TOC (LLM reasoning)
   - `toc_extractor()` → Extract TOC content, detect page numbers
4. **Branch based on TOC presence:**
   - **With TOC & page numbers:** `process_toc_with_page_numbers()`
     - Transform raw TOC to JSON structure
     - Extract physical indices from main content pages
     - Calculate page offset correction
   - **With TOC, no page numbers:** `process_toc_no_page_numbers()`
     - Transform raw TOC to JSON structure
     - Use page scanning to locate section starts
   - **No TOC:** `process_no_toc()`
     - Generate structure directly from document content using LLM
5. `meta_processor()` → Unified orchestrator applying chosen strategy
6. `verify_toc()` → Validate extracted structure (random sampling with LLM)
7. `fix_incorrect_toc_with_retries()` → Correct misidentified sections (up to 3 attempts)
8. `tree_parser()` → Post-process into hierarchical tree with `list_to_tree()`
9. Optional enrichment:
   - `add_node_text()` → Add page content to nodes
   - `generate_summaries_for_structure()` → Generate node summaries (async)
   - `generate_doc_description()` → Create document-level summary

**Markdown Processing Pipeline:**

1. `run_pageindex.py` → Parse arguments, validate markdown file
2. `extract_nodes_from_markdown()` → Parse header hierarchy
3. `extract_node_text_content()` → Assign text content to each node
4. `update_node_list_with_text_token_count()` → Calculate token counts
5. Optional `tree_thinning_for_index()` → Merge shallow sections if enabled
6. `build_tree_from_nodes()` → Convert flat list to tree structure
7. `generate_summaries_for_structure_md()` → Async summary generation

**State Management:**

- Page list stored as tuples: `(text_content, token_count)`
- Physical indices track actual document page numbers (1-indexed)
- Structure nodes contain: title, structure code (e.g., "1.2.3"), physical_index, optional summary/nodes
- Configuration loaded once at startup via `ConfigLoader.load()`

## Key Abstractions

**TOC Extraction State Machine:**

- Purpose: Determine optimal extraction strategy based on document characteristics
- Pattern: Function selection based on boolean conditions (has_toc, has_page_numbers)
- Location: `page_index.py` functions: `find_toc_pages()`, `detect_page_index()`, `toc_extractor()`

**Physical Index Resolution:**

- Purpose: Map logical TOC page numbers to actual document page positions
- Pattern: Offset calculation and validation against actual page list
- Location: Functions like `calculate_page_offset()`, `add_page_offset_to_toc_json()`, `convert_physical_index_to_int()`
- Example: If TOC claims page 5 starts at physical page 8, offset = 3; apply offset to all entries

**Hierarchical Tree Construction:**

- Purpose: Convert flat structure list into nested node hierarchy
- Pattern: Stack-based tree building tracking parent/child relationships via depth levels
- Location: `list_to_tree()` in utils.py, `build_tree_from_nodes()` in page_index_md.py
- Structure: Recursive node objects with optional `nodes` array for children

**Concurrent LLM Validation:**

- Purpose: Validate multiple structure entries against actual document content in parallel
- Pattern: `asyncio.gather()` for concurrent API calls with structured result aggregation
- Location: `check_title_appearance_in_start_concurrent()`, `fix_incorrect_toc()`
- Benefit: Reduces total validation time for large documents

## Entry Points

**CLI Entry (run_pageindex.py):**
- Location: `run_pageindex.py` lines 7-133
- Triggers: Command-line invocation with `--pdf_path` or `--md_path`
- Responsibilities:
  - Argument parsing and validation
  - File existence/format checking
  - Configuration creation via options
  - Output directory management
  - JSON result serialization

**Programmatic API (pageindex/__init__.py):**
- Location: `pageindex/__init__.py` exports
- Triggers: `from pageindex import page_index` or `from pageindex import md_to_tree`
- Responsibilities:
  - `page_index()` function: High-level PDF processing with optional parameters
  - `md_to_tree()` function: Async markdown processing
  - Configuration loading and merging with user options

**Internal Orchestrator (page_index.py):**
- Location: `page_index_main()` function (lines 1058-1100)
- Triggers: Called by CLI or API entry points
- Responsibilities:
  - PDF validation and page extraction
  - Logger initialization
  - Async execution coordination
  - Optional node text/summary/ID addition

## Error Handling

**Strategy:** Try-catch with LLM retry logic and graceful degradation

**Patterns:**

1. **LLM API Failures:**
   - Implemented in `ChatGPT_API()`, `ChatGPT_API_async()`, `ChatGPT_API_with_finish_reason()`
   - Max 10 retries with 1-second delays between attempts
   - Returns "Error" string on final failure (caught and logged)

2. **TOC Detection Failures:**
   - No TOC found → Fall back to `process_no_toc()` (direct content parsing)
   - Invalid TOC → Fallback to mode without page numbers
   - Accuracy too low → Retry with different mode up to 3 attempts

3. **Physical Index Validation:**
   - `validate_and_truncate_physical_indices()`: Detect and remove indices exceeding document length
   - Prevents downstream errors from broken/incomplete PDFs

4. **Data Parsing Errors:**
   - `extract_json()` in utils.py: Handles malformed LLM JSON responses
   - Attempts cleanup (remove trailing commas, replace Python None with null)
   - Returns empty dict `{}` on failure

## Cross-Cutting Concerns

**Logging:**
- Mechanism: `JsonLogger` class in utils.py (lines 309-346)
- Behavior: Appends all log entries to JSON file in `./logs/` directory
- Format: `{pdf_name}_{timestamp}.json`
- Content: Structured logs of each processing stage

**Token Counting:**
- Mechanism: `count_tokens()` in utils.py using tiktoken
- Purpose: Track document size and enforce max-token limits per node
- Used in: Node grouping, summary thresholds, node splitting

**Configuration Management:**
- Mechanism: `ConfigLoader` class merges defaults from `config.yaml` with runtime overrides
- Defaults: `pageindex/config.yaml` specifies model, page limits, feature flags
- Override: CLI args or function parameters override defaults

**JSON Transformation:**
- Mechanism: Post-processing functions transform raw LLM output into tree structure
- Key functions: `list_to_tree()`, `post_processing()`, `remove_page_number()`, `clean_structure_post()`
- Purpose: Normalize, clean, and nest flat structure lists into hierarchies
