"""Data models for failure analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FailureInput:
    """Normalized representation of an API failure."""

    test_name: str = ""
    expected: dict[str, Any] = field(default_factory=dict)
    actual: dict[str, Any] = field(default_factory=dict)
    response: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""

    @property
    def is_structured(self) -> bool:
        return bool(self.expected or self.actual or self.response)


@dataclass
class CauseWithConfidence:
    """A likely cause with a confidence score."""

    cause: str
    confidence: float  # 0.0 – 1.0

    def __str__(self) -> str:
        pct = round(self.confidence * 100)
        return f"{self.cause} (confidence: {pct}%)"


@dataclass
class SuggestedFix:
    """A structured, actionable fix suggestion."""

    description: str
    type: str = ""      # e.g. "add_header", "fix_payload", "change_role"
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class PatternInsight:
    """A detected pattern across multiple failures."""

    pattern: str
    occurrences: int
    root_cause: str
    suggested_fix: str


@dataclass
class AnalysisResult:
    """Structured output from AI analysis."""

    summary: str = ""
    likely_causes: list[CauseWithConfidence] = field(default_factory=list)
    suggested_fixes: list[SuggestedFix] = field(default_factory=list)
    patterns: list[PatternInsight] = field(default_factory=list)
