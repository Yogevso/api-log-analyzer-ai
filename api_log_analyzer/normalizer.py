"""Normalize parsed input into a FailureInput model."""

from __future__ import annotations

from typing import Any

from api_log_analyzer.models import FailureInput


def normalize(data: dict[str, Any]) -> FailureInput:
    """Convert a parsed dict into a ``FailureInput``.

    Handles multiple input shapes:
    - Full structured input with ``expected`` / ``actual`` / ``response``
    - Flat fields like ``status_code``, ``body``, ``headers``
    - Output from ``api-contract-tester``
    - Raw text fallback
    """
    # Already-structured input
    if any(k in data for k in ("expected", "actual", "response")):
        return FailureInput(
            test_name=data.get("test_name", data.get("name", "")),
            expected=data.get("expected", {}),
            actual=data.get("actual", {}),
            response=data.get("response", {}),
            raw_text=data.get("raw_text", ""),
        )

    # Flat failure dict (e.g. {"status_code": 403, "body": {...}})
    if any(k in data for k in ("status_code", "body", "headers", "error", "message")):
        return FailureInput(
            test_name=data.get("test_name", data.get("name", "")),
            actual={
                k: data[k]
                for k in ("status_code", "body", "headers", "error", "message")
                if k in data
            },
            response=data,
        )

    # api-contract-tester output format
    if "failures" in data and isinstance(data["failures"], list):
        failures = normalize_batch(data)
        if len(failures) == 1:
            return failures[0]
        # Multiple failures — pack into a single FailureInput for single-mode
        return FailureInput(
            test_name=data.get("test_name", "multiple failures"),
            response=data,
            raw_text="",
        )

    # Raw text fallback
    return FailureInput(raw_text=data.get("raw_text", str(data)))


def normalize_batch(data: dict[str, Any]) -> list[FailureInput]:
    """Normalize input into a list of ``FailureInput`` objects.

    Used by batch/pattern analysis to get individual failures.
    """
    if "failures" in data and isinstance(data["failures"], list):
        return [normalize(f) for f in data["failures"]]
    # Single failure — wrap it
    return [normalize(data)]
