# Execution Plan

## Phase 1 — Skeleton ✅
- Project structure with `pyproject.toml`
- CLI entry point with Click
- Basic command parsing

## Phase 2 — Input Handling ✅
- JSON parsing (`parser.py`)
- Stdin support
- Validation and fallback to raw text

## Phase 3 — Prompt System ✅
- Structured prompt builder (`prompt_builder.py`)
- System prompt for consistent AI output
- Clean formatting of expected/actual data

## Phase 4 — AI Integration ✅
- OpenAI API connection (`ai_engine.py`)
- Response parsing into structured sections
- Error handling for missing API key

## Phase 5 — Output Formatting ✅
- Text format for terminal readability
- JSON format for programmatic use
- Clean section-based output

## Phase 6 — Integration with API Tester ✅
- Support `api-contract-tester` output format (failures list)
- Sample input files for testing
- Seamless normalization pipeline

## Phase 7 — Polish ✅
- Example failure files
- Unit tests for all modules
- Professional README
- GitHub Actions CI
