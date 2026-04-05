# API Log Analyzer AI

> **Part of the [Orchestrix Platform](https://github.com/Yogevso/Orchestrix-Platform)** — the AI-powered debugging layer for API failure analysis.

[![CI](https://github.com/Yogevso/api-log-analyzer-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Yogevso/api-log-analyzer-ai/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Developer debugging tool powered by AI** — analyzes API failures, test outputs, and logs to identify likely root causes and suggest actionable fixes.

Not a chatbot — a focused developer tool built for real debugging workflows.

---

## Example Use Case

After a deployment, multiple API endpoints start returning 403 errors. Instead of debugging each endpoint manually, you run:

```bash
analyze-failure batch results.json
```

The tool detects a pattern across failures and suggests that the authentication middleware or service account permissions are misconfigured — helping you identify the issue in seconds instead of minutes.

---

## Why This Project

Debugging API failures is often slow and repetitive. Developers manually inspect responses, logs, and expected values to identify issues.

This tool automates that process by combining structured failure data with AI reasoning to provide fast, actionable explanations. It focuses on identifying patterns across failures, not just analyzing individual errors — reflecting how real debugging often works in production systems.

It can be used locally during development or in CI pipelines to explain test failures automatically and speed up debugging during deployments.

---

## What It Does

You run your API tests. Something fails. Instead of manually inspecting status codes, response bodies, and headers — you pipe the failure into `analyze-failure` and get:

- **Summary** — what went wrong
- **Likely Causes** with **confidence scores** — why it probably happened and how certain the analysis is
- **Suggested Fixes** with **category tags** — what to do about it, structured for action
- **Pattern Detection** — when analyzing multiple failures, identifies systemic issues across endpoints

## Key Features

### Confidence Scoring

Each likely cause includes a confidence score, so you know which issues to investigate first:

```
Likely Causes:
  - Missing Authorization header (confidence: 85%)
  - Expired token (confidence: 60%)
```

### Failure Pattern Recognition

Analyze multiple failures together to detect systemic issues — not just individual errors:

```bash
analyze-failure batch failures.json
```

```
Detected Patterns:
  - Repeated HTTP 403 across 3 failures
    Root cause: Authorization / permissions failure across multiple endpoints
    Fix: Check role assignments, permission policies, or auth middleware misconfiguration

Summary:
  Multiple endpoints are returning 403 Forbidden, indicating a systemic auth issue.

Likely Causes:
  - Auth middleware misconfiguration after recent deployment (confidence: 90%)
  - Service account token expired or rotated (confidence: 70%)

Suggested Fixes:
  - [fix_config] Review auth middleware configuration and recent changes
  - [check_service] Verify token validity and rotation schedule
```

### Structured Fix Suggestions

Each fix is tagged with a category for easy automation:

```json
{
  "suggested_fixes": [
    { "type": "add_header", "description": "Add Authorization: Bearer <token>" },
    { "type": "fix_config", "description": "Review auth middleware settings" }
  ]
}
```

---

## Quick Start

### Install

```bash
git clone https://github.com/Yogevso/api-log-analyzer-ai.git
cd api-log-analyzer-ai
pip install -e ".[dev]"
```

### Configure

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=sk-...
```

### Use

```bash
# Analyze a single failure
analyze-failure examples/sample_failure.json

# Analyze multiple failures — detect patterns
analyze-failure batch examples/batch_auth_failures.json

# Pipe input from stdin
echo '{"status_code": 403, "body": {"error": "forbidden"}}' | analyze-failure analyze --stdin

# JSON output for scripting / CI
analyze-failure examples/auth_failure.json --format json

# Verbose mode (shows the prompt sent to AI)
analyze-failure examples/sample_failure.json --verbose
```

---

## Input Formats

### Structured JSON (recommended)

```json
{
  "test_name": "GET /api/users - should return 200",
  "expected": { "status_code": 200 },
  "actual": {
    "status_code": 403,
    "body": { "error": "forbidden", "message": "Insufficient permissions" }
  }
}
```

### Batch failures (for pattern detection)

```json
{
  "failures": [
    {
      "test_name": "GET /api/users",
      "expected": { "status_code": 200 },
      "actual": { "status_code": 403, "body": { "error": "forbidden" } }
    },
    {
      "test_name": "GET /api/orders",
      "expected": { "status_code": 200 },
      "actual": { "status_code": 403, "body": { "error": "forbidden" } }
    }
  ]
}
```

### Flat failure object

```json
{
  "status_code": 500,
  "body": { "error": "Internal Server Error" },
  "headers": { "content-type": "application/json" }
}
```

### Raw text

```bash
echo "ERROR 2026-04-01 connection refused at db:5432" | analyze-failure analyze --stdin
```

---

## Output Examples

### Single failure analysis

```
Summary:
  The API returned 403 Forbidden instead of the expected 200 OK.

Likely Causes:
  - Missing or invalid Authorization header (confidence: 85%)
  - The authenticated user lacks the required role (confidence: 65%)

Suggested Fixes:
  - [add_header] Add a valid Bearer token in the Authorization header
  - [change_role] Verify the user has the correct role assigned
```

### Batch pattern analysis

```
Detected Patterns:
  - Repeated HTTP 403 across 3 failures
    Root cause: Authorization / permissions failure across multiple endpoints
    Fix: Check role assignments, permission policies, or auth middleware misconfiguration
  - Repeated error "forbidden" across 3 failures
    Root cause: Multiple endpoints returning the same error: "forbidden"
    Fix: Investigate shared middleware or upstream service producing this error

Summary:
  Three endpoints are consistently returning 403, pointing to a systemic auth issue
  rather than individual endpoint misconfigurations.

Likely Causes:
  - Auth middleware rejecting all requests due to misconfiguration (confidence: 90%)
  - Service account permissions were revoked or changed (confidence: 70%)

Suggested Fixes:
  - [fix_config] Audit auth middleware configuration and recent deployments
  - [check_service] Verify service account permissions and token validity
```

---

## Architecture

```
CLI (click)
  │
  ├── Input Parser        → JSON or raw text
  ├── Normalizer          → Unified FailureInput model
  ├── Pattern Detector    → Cross-failure pattern recognition (batch mode)
  ├── Prompt Builder      → Structured prompt for AI
  ├── AI Engine           → OpenAI API call + response parsing
  └── Formatter           → Text or JSON output (with confidence + fix types)
```

## Project Structure

```
api-log-analyzer-ai/
├── api_log_analyzer/
│   ├── cli.py               # CLI entry point (analyze + batch commands)
│   ├── parser.py            # Input parsing (JSON / raw text)
│   ├── normalizer.py        # Normalize to FailureInput model
│   ├── pattern_detector.py  # Cross-failure pattern recognition
│   ├── prompt_builder.py    # Build structured AI prompts
│   ├── ai_engine.py         # OpenAI integration + response parsing
│   ├── formatter.py         # Output formatting (text / JSON)
│   └── models.py            # Data models (with confidence + fix types)
├── tests/                   # Unit tests (37 tests)
├── examples/                # Sample failure inputs (single + batch)
├── docs/                    # PRD and execution plan
├── .github/workflows/       # CI pipeline
├── pyproject.toml           # Project config
└── README.md
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=api_log_analyzer
```

## CLI Reference

```
Usage: analyze-failure [OPTIONS] COMMAND [ARGS]...

Commands:
  analyze  Analyze a single API failure (default)
  batch    Analyze multiple failures together and detect patterns

Options for both commands:
  --stdin               Read input from stdin
  --verbose             Show verbose output including the prompt
  --format [text|json]  Output format (default: text)
  --help                Show this message and exit
```

```bash
# These are equivalent:
analyze-failure failure.json
analyze-failure analyze failure.json
```

## Integration with api-contract-tester

This tool is designed to work seamlessly with [api-contract-tester](https://github.com/Yogevso/api-contract-tester):

```bash
# Single failure
api-contract-tester run --output failure.json
analyze-failure failure.json

# Batch pattern analysis
api-contract-tester run --output results.json
analyze-failure batch results.json
```

## License

MIT
