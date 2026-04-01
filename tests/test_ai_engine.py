"""Tests for the AI engine response parser (no API calls)."""

from api_log_analyzer.ai_engine import _parse_response, _parse_confidence, _parse_fix_type
from api_log_analyzer.models import AnalysisResult


class TestParseResponse:
    def test_well_formatted_response(self):
        text = (
            "Summary:\n"
            "The request returned 403 instead of 200.\n\n"
            "Likely Causes:\n"
            "- Missing Authorization header (confidence: 0.85)\n"
            "- Insufficient role permissions (confidence: 0.60)\n\n"
            "Suggested Fixes:\n"
            "- [add_header] Add a valid Bearer token\n"
            "- [change_role] Use an admin account\n"
        )
        result = _parse_response(text)
        assert isinstance(result, AnalysisResult)
        assert "403" in result.summary
        assert len(result.likely_causes) == 2
        assert result.likely_causes[0].confidence == 0.85
        assert result.likely_causes[1].confidence == 0.60
        assert len(result.suggested_fixes) == 2
        assert result.suggested_fixes[0].type == "add_header"
        assert result.suggested_fixes[1].type == "change_role"

    def test_response_without_confidence(self):
        text = (
            "Summary:\n"
            "Server error.\n\n"
            "Likely Causes:\n"
            "- Database connection timeout\n\n"
            "Suggested Fixes:\n"
            "- Check database connectivity\n"
        )
        result = _parse_response(text)
        assert result.likely_causes[0].confidence == 0.0
        assert result.likely_causes[0].cause == "Database connection timeout"
        assert result.suggested_fixes[0].type == "other"

    def test_fallback_on_unstructured(self):
        text = "Something unexpected happened."
        result = _parse_response(text)
        assert result.summary == "Something unexpected happened."
        assert result.likely_causes == []
        assert result.suggested_fixes == []


class TestParseConfidence:
    def test_with_confidence(self):
        cause, score = _parse_confidence("Missing header (confidence: 0.85)")
        assert cause == "Missing header"
        assert score == 0.85

    def test_without_confidence(self):
        cause, score = _parse_confidence("Missing header")
        assert cause == "Missing header"
        assert score == 0.0

    def test_clamp_high(self):
        _, score = _parse_confidence("Bad (confidence: 1.5)")
        assert score == 1.0


class TestParseFixType:
    def test_with_type(self):
        fix_type, desc = _parse_fix_type("[add_header] Add Authorization")
        assert fix_type == "add_header"
        assert desc == "Add Authorization"

    def test_without_type(self):
        fix_type, desc = _parse_fix_type("Just do something")
        assert fix_type == "other"
        assert desc == "Just do something"
