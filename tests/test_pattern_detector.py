"""Tests for the pattern detector."""

from api_log_analyzer.pattern_detector import detect_patterns
from api_log_analyzer.models import FailureInput


class TestDetectPatterns:
    def test_no_patterns_with_single_failure(self):
        failures = [FailureInput(actual={"status_code": 403})]
        assert detect_patterns(failures) == []

    def test_repeated_status_code(self):
        failures = [
            FailureInput(
                test_name="GET /api/users",
                actual={"status_code": 403},
            ),
            FailureInput(
                test_name="GET /api/orders",
                actual={"status_code": 403},
            ),
            FailureInput(
                test_name="GET /api/items",
                actual={"status_code": 403},
            ),
        ]
        patterns = detect_patterns(failures)
        status_patterns = [p for p in patterns if "HTTP 403" in p.pattern]
        assert len(status_patterns) == 1
        assert status_patterns[0].occurrences == 3
        assert "authorization" in status_patterns[0].root_cause.lower() or \
               "permissions" in status_patterns[0].root_cause.lower()

    def test_repeated_error_message(self):
        failures = [
            FailureInput(actual={"status_code": 401, "body": {"error": "unauthorized"}}),
            FailureInput(actual={"status_code": 401, "body": {"error": "unauthorized"}}),
        ]
        patterns = detect_patterns(failures)
        error_patterns = [p for p in patterns if "unauthorized" in p.pattern]
        assert len(error_patterns) == 1
        assert error_patterns[0].occurrences == 2

    def test_endpoint_prefix_pattern(self):
        failures = [
            FailureInput(
                test_name="GET /api/users - list",
                actual={"status_code": 500},
            ),
            FailureInput(
                test_name="POST /api/users - create",
                actual={"status_code": 500},
            ),
        ]
        patterns = detect_patterns(failures)
        endpoint_patterns = [p for p in patterns if "/api/users" in p.pattern]
        assert len(endpoint_patterns) == 1

    def test_mixed_status_codes_no_pattern(self):
        failures = [
            FailureInput(actual={"status_code": 403}),
            FailureInput(actual={"status_code": 500}),
        ]
        patterns = detect_patterns(failures)
        # No repeated status code → no status code pattern
        status_patterns = [p for p in patterns if "HTTP" in p.pattern]
        assert len(status_patterns) == 0

    def test_500_pattern_hint(self):
        failures = [
            FailureInput(actual={"status_code": 500}),
            FailureInput(actual={"status_code": 500}),
        ]
        patterns = detect_patterns(failures)
        status_patterns = [p for p in patterns if "HTTP 500" in p.pattern]
        assert len(status_patterns) == 1
        assert "backend" in status_patterns[0].root_cause.lower() or \
               "server" in status_patterns[0].root_cause.lower()
