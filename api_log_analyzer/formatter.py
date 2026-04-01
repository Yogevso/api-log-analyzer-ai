"""Format AnalysisResult for terminal or JSON output."""

from __future__ import annotations

import json

from api_log_analyzer.models import AnalysisResult


def format_result(result: AnalysisResult, fmt: str = "text") -> str:
    """Return a formatted string based on the requested format."""
    if fmt == "json":
        return _format_json(result)
    return _format_text(result)


def _format_text(result: AnalysisResult) -> str:
    lines: list[str] = []

    if result.patterns:
        lines.append("Detected Patterns:")
        for p in result.patterns:
            lines.append(f"  - {p.pattern}")
            lines.append(f"    Root cause: {p.root_cause}")
            lines.append(f"    Fix: {p.suggested_fix}")
        lines.append("")

    if result.summary:
        lines.append("Summary:")
        lines.append(f"  {result.summary}")
        lines.append("")

    if result.likely_causes:
        lines.append("Likely Causes:")
        for cause in result.likely_causes:
            if cause.confidence > 0:
                pct = round(cause.confidence * 100)
                lines.append(f"  - {cause.cause} (confidence: {pct}%)")
            else:
                lines.append(f"  - {cause.cause}")
        lines.append("")

    if result.suggested_fixes:
        lines.append("Suggested Fixes:")
        for fix in result.suggested_fixes:
            if fix.type and fix.type != "other":
                lines.append(f"  - [{fix.type}] {fix.description}")
            else:
                lines.append(f"  - {fix.description}")
        lines.append("")

    return "\n".join(lines).rstrip()


def _format_json(result: AnalysisResult) -> str:
    data: dict = {
        "summary": result.summary,
        "likely_causes": [
            {"cause": c.cause, "confidence": c.confidence}
            for c in result.likely_causes
        ],
        "suggested_fixes": [
            {"type": f.type, "description": f.description, **f.details}
            for f in result.suggested_fixes
        ],
    }
    if result.patterns:
        data["patterns"] = [
            {
                "pattern": p.pattern,
                "occurrences": p.occurrences,
                "root_cause": p.root_cause,
                "suggested_fix": p.suggested_fix,
            }
            for p in result.patterns
        ]
    return json.dumps(data, indent=2)
