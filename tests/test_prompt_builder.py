"""Tests for the prompt builder."""

from api_log_analyzer.prompt_builder import build_prompt, build_batch_prompt
from api_log_analyzer.models import FailureInput, PatternInsight


class TestBuildPrompt:
    def test_structured_prompt_contains_sections(self):
        failure = FailureInput(
            test_name="GET /users",
            expected={"status_code": 200},
            actual={"status_code": 403, "body": {"error": "forbidden"}},
        )
        prompt = build_prompt(failure)
        assert "GET /users" in prompt
        assert "Expected:" in prompt
        assert "Actual:" in prompt
        assert "200" in prompt
        assert "403" in prompt
        assert "suggested fixes" in prompt.lower()

    def test_raw_text_prompt(self):
        failure = FailureInput(raw_text="connection refused")
        prompt = build_prompt(failure)
        assert "Raw input:" in prompt
        assert "connection refused" in prompt

    def test_no_duplicate_response_section(self):
        data = {"status_code": 500}
        failure = FailureInput(actual=data, response=data)
        prompt = build_prompt(failure)
        assert prompt.count("Full Response:") == 0


class TestBuildBatchPrompt:
    def test_batch_prompt_includes_all_failures(self):
        failures = [
            FailureInput(test_name="GET /a", actual={"status_code": 403}),
            FailureInput(test_name="POST /b", actual={"status_code": 403}),
        ]
        prompt = build_batch_prompt(failures)
        assert "2 API failures" in prompt
        assert "Failure 1" in prompt
        assert "Failure 2" in prompt
        assert "GET /a" in prompt
        assert "POST /b" in prompt

    def test_batch_prompt_includes_patterns(self):
        failures = [
            FailureInput(actual={"status_code": 403}),
            FailureInput(actual={"status_code": 403}),
        ]
        patterns = [
            PatternInsight("Repeated 403", 2, "Auth issue", "Fix auth"),
        ]
        prompt = build_batch_prompt(failures, patterns)
        assert "Detected Patterns" in prompt
        assert "Repeated 403" in prompt
        assert "Auth issue" in prompt
