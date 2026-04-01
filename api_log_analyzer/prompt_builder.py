"""Build a structured prompt for the AI engine."""

from __future__ import annotations

import json

from api_log_analyzer.models import FailureInput, PatternInsight

SYSTEM_PROMPT = (
    "You are a senior backend debugging assistant. "
    "Given an API failure, you provide a concise structured analysis.\n"
    "Always respond in this exact format:\n\n"
    "Summary:\n<one or two sentence summary>\n\n"
    "Likely Causes:\n"
    "- <cause 1> (confidence: <0.00-1.00>)\n"
    "- <cause 2> (confidence: <0.00-1.00>)\n...\n\n"
    "Suggested Fixes:\n"
    "- [<type>] <fix description>\n...\n\n"
    "For each cause, assign a confidence score from 0.00 to 1.00 based on how "
    "likely that cause explains the failure.\n"
    "For each fix, prefix it with a category in square brackets. Categories: "
    "add_header, fix_payload, change_role, fix_url, fix_config, check_service, other.\n\n"
    "Be specific. Reference status codes, headers, and field names when relevant. "
    "Do not repeat the input. Do not add generic advice."
)

BATCH_SYSTEM_PROMPT = (
    "You are a senior backend debugging assistant analyzing MULTIPLE API failures together. "
    "Look for cross-cutting patterns and systemic issues.\n"
    "Always respond in this exact format:\n\n"
    "Summary:\n<one or two sentence summary of the overall situation>\n\n"
    "Likely Causes:\n"
    "- <cause 1> (confidence: <0.00-1.00>)\n"
    "- <cause 2> (confidence: <0.00-1.00>)\n...\n\n"
    "Suggested Fixes:\n"
    "- [<type>] <fix description>\n...\n\n"
    "For each cause, assign a confidence score from 0.00 to 1.00.\n"
    "For each fix, prefix with a category in brackets: "
    "add_header, fix_payload, change_role, fix_url, fix_config, check_service, other.\n\n"
    "Focus on SYSTEMIC root causes, not individual failures. "
    "Be specific. Do not repeat the input."
)


def build_prompt(failure: FailureInput) -> str:
    """Construct a user-facing prompt describing a single failure."""
    parts: list[str] = ["You are debugging an API failure.\n"]

    if failure.test_name:
        parts.append(f"Test: {failure.test_name}\n")

    if failure.expected:
        parts.append("Expected:")
        parts.append(_format_dict(failure.expected))

    if failure.actual:
        parts.append("Actual:")
        parts.append(_format_dict(failure.actual))

    if failure.response and failure.response != failure.actual:
        parts.append("Full Response:")
        parts.append(_format_dict(failure.response))

    if failure.raw_text and not failure.is_structured:
        parts.append("Raw input:")
        parts.append(failure.raw_text)

    parts.append(
        "\nExplain:\n"
        "1. What failed\n"
        "2. Likely causes (with confidence scores)\n"
        "3. Suggested fixes (with category tags)"
    )

    return "\n".join(parts)


def build_batch_prompt(
    failures: list[FailureInput],
    patterns: list[PatternInsight] | None = None,
) -> str:
    """Construct a prompt for analyzing multiple failures together."""
    parts: list[str] = [
        f"You are debugging {len(failures)} API failures that occurred together.\n"
    ]

    # Include detected patterns as context for the AI
    if patterns:
        parts.append("Detected Patterns (from static analysis):")
        for p in patterns:
            parts.append(f"  - {p.pattern}")
            parts.append(f"    Possible cause: {p.root_cause}")
        parts.append("")

    for i, failure in enumerate(failures, 1):
        parts.append(f"--- Failure {i} ---")
        if failure.test_name:
            parts.append(f"Test: {failure.test_name}")
        if failure.expected:
            parts.append(f"Expected: {json.dumps(failure.expected, default=str)}")
        if failure.actual:
            parts.append(f"Actual: {json.dumps(failure.actual, default=str)}")
        if failure.raw_text and not failure.is_structured:
            parts.append(f"Raw: {failure.raw_text}")
        parts.append("")

    parts.append(
        "Analyze these failures TOGETHER. Focus on:\n"
        "1. What systemic issue connects these failures\n"
        "2. Likely root causes (with confidence scores)\n"
        "3. Suggested fixes (with category tags)"
    )

    return "\n".join(parts)


def _format_dict(d: dict) -> str:
    """Pretty-print a dict for inclusion in a prompt."""
    try:
        return json.dumps(d, indent=2, default=str) + "\n"
    except (TypeError, ValueError):
        return str(d) + "\n"
