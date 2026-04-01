"""Tests for the formatter."""

from api_log_analyzer.formatter import format_result
from api_log_analyzer.models import (
    AnalysisResult,
    CauseWithConfidence,
    PatternInsight,
    SuggestedFix,
)


class TestFormatResult:
    def test_text_format_with_confidence(self):
        result = AnalysisResult(
            summary="The request was rejected.",
            likely_causes=[
                CauseWithConfidence("Missing auth header", 0.85),
                CauseWithConfidence("Expired token", 0.60),
            ],
            suggested_fixes=[
                SuggestedFix("Add Bearer token", type="add_header"),
                SuggestedFix("Refresh credentials", type="other"),
            ],
        )
        text = format_result(result, fmt="text")
        assert "Summary:" in text
        assert "The request was rejected." in text
        assert "Likely Causes:" in text
        assert "Missing auth header (confidence: 85%)" in text
        assert "Expired token (confidence: 60%)" in text
        assert "Suggested Fixes:" in text
        assert "[add_header] Add Bearer token" in text
        # "other" type should not be displayed
        assert "Refresh credentials" in text
        assert "[other]" not in text

    def test_text_format_without_confidence(self):
        result = AnalysisResult(
            likely_causes=[CauseWithConfidence("Unknown issue", 0.0)],
        )
        text = format_result(result, fmt="text")
        assert "- Unknown issue" in text
        assert "confidence" not in text

    def test_text_format_with_patterns(self):
        result = AnalysisResult(
            summary="Systemic auth failure.",
            patterns=[
                PatternInsight(
                    pattern="Repeated HTTP 403 across 3 failures",
                    occurrences=3,
                    root_cause="Auth middleware misconfiguration",
                    suggested_fix="Check auth middleware",
                )
            ],
        )
        text = format_result(result, fmt="text")
        assert "Detected Patterns:" in text
        assert "Repeated HTTP 403 across 3 failures" in text
        assert "Auth middleware misconfiguration" in text

    def test_json_format(self):
        result = AnalysisResult(
            summary="Server error.",
            likely_causes=[CauseWithConfidence("DB down", 0.90)],
            suggested_fixes=[SuggestedFix("Check DB connection", type="check_service")],
        )
        import json

        text = format_result(result, fmt="json")
        data = json.loads(text)
        assert data["summary"] == "Server error."
        assert data["likely_causes"][0]["cause"] == "DB down"
        assert data["likely_causes"][0]["confidence"] == 0.90
        assert data["suggested_fixes"][0]["type"] == "check_service"

    def test_json_format_with_patterns(self):
        import json

        result = AnalysisResult(
            summary="Pattern found.",
            patterns=[
                PatternInsight("Repeated 403", 3, "Auth issue", "Fix auth")
            ],
        )
        data = json.loads(format_result(result, fmt="json"))
        assert "patterns" in data
        assert data["patterns"][0]["occurrences"] == 3

    def test_empty_result(self):
        result = AnalysisResult()
        text = format_result(result, fmt="text")
        assert text == ""
