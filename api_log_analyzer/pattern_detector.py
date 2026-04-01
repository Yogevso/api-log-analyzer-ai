"""Detect patterns across multiple API failures."""

from __future__ import annotations

from collections import Counter
from typing import Any

from api_log_analyzer.models import FailureInput, PatternInsight


def detect_patterns(failures: list[FailureInput]) -> list[PatternInsight]:
    """Analyze a batch of failures and return detected patterns.

    This is deterministic pre-processing that runs *before* the AI call,
    giving the prompt builder concrete pattern data to include.
    """
    if len(failures) < 2:
        return []

    insights: list[PatternInsight] = []

    insights.extend(_detect_status_code_patterns(failures))
    insights.extend(_detect_error_message_patterns(failures))
    insights.extend(_detect_endpoint_patterns(failures))

    return insights


def _detect_status_code_patterns(failures: list[FailureInput]) -> list[PatternInsight]:
    """Find repeated status codes across failures."""
    codes: list[int] = []
    for f in failures:
        code = _get_status_code(f)
        if code is not None:
            codes.append(code)

    insights: list[PatternInsight] = []
    for code, count in Counter(codes).items():
        if count < 2:
            continue

        root_cause, fix = _status_code_hint(code)
        insights.append(
            PatternInsight(
                pattern=f"Repeated HTTP {code} across {count} failures",
                occurrences=count,
                root_cause=root_cause,
                suggested_fix=fix,
            )
        )
    return insights


def _detect_error_message_patterns(failures: list[FailureInput]) -> list[PatternInsight]:
    """Find repeated error keywords in response bodies."""
    keywords: list[str] = []
    for f in failures:
        body = f.actual.get("body") or f.response.get("body") or {}
        if isinstance(body, dict):
            msg = body.get("error", "") or body.get("message", "")
            if msg:
                keywords.append(str(msg).lower())

    insights: list[PatternInsight] = []
    for kw, count in Counter(keywords).items():
        if count < 2:
            continue
        insights.append(
            PatternInsight(
                pattern=f'Repeated error "{kw}" across {count} failures',
                occurrences=count,
                root_cause=f'Multiple endpoints returning the same error: "{kw}"',
                suggested_fix="Investigate shared middleware or upstream service producing this error",
            )
        )
    return insights


def _detect_endpoint_patterns(failures: list[FailureInput]) -> list[PatternInsight]:
    """Detect when multiple failures share the same URL prefix."""
    prefixes: list[str] = []
    for f in failures:
        name = f.test_name
        # Extract path-like prefix (e.g. "GET /api/users" → "/api/users")
        for part in name.split():
            if part.startswith("/"):
                segments = part.strip("/").split("/")
                if len(segments) >= 2:
                    prefixes.append("/" + "/".join(segments[:2]))
                break

    insights: list[PatternInsight] = []
    for prefix, count in Counter(prefixes).items():
        if count < 2:
            continue
        insights.append(
            PatternInsight(
                pattern=f"Multiple failures under {prefix} ({count} endpoints)",
                occurrences=count,
                root_cause=f"Possible issue with the {prefix} service or its middleware",
                suggested_fix=f"Check health, config, and middleware for the {prefix} route group",
            )
        )
    return insights


# ── helpers ──────────────────────────────────────────────────────────

def _get_status_code(f: FailureInput) -> int | None:
    code = f.actual.get("status_code") or f.response.get("status_code")
    if code is not None:
        try:
            return int(code)
        except (TypeError, ValueError):
            return None
    return None


_STATUS_HINTS: dict[int, tuple[str, str]] = {
    401: (
        "Authentication failure across multiple endpoints",
        "Check token validity, auth middleware configuration, or credential rotation",
    ),
    403: (
        "Authorization / permissions failure across multiple endpoints",
        "Check role assignments, permission policies, or auth middleware misconfiguration",
    ),
    404: (
        "Multiple endpoints not found",
        "Check routing configuration, deployment state, or base URL",
    ),
    500: (
        "Repeated server errors suggesting a systemic backend issue",
        "Check shared dependencies (database, cache, external services) and recent deployments",
    ),
    502: (
        "Bad gateway errors indicating upstream service problems",
        "Check upstream service health and load balancer configuration",
    ),
    503: (
        "Service unavailable — possible overload or maintenance",
        "Check service health, scaling policies, and deployment status",
    ),
}


def _status_code_hint(code: int) -> tuple[str, str]:
    if code in _STATUS_HINTS:
        return _STATUS_HINTS[code]
    return (
        f"Multiple endpoints returning HTTP {code}",
        f"Investigate shared infrastructure or middleware causing HTTP {code}",
    )
