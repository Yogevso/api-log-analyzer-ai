"""Tests for the normalizer."""

from api_log_analyzer.normalizer import normalize, normalize_batch
from api_log_analyzer.models import FailureInput


class TestNormalize:
    def test_structured_input(self):
        data = {
            "test_name": "GET /users",
            "expected": {"status_code": 200},
            "actual": {"status_code": 403},
        }
        result = normalize(data)
        assert isinstance(result, FailureInput)
        assert result.test_name == "GET /users"
        assert result.expected == {"status_code": 200}
        assert result.actual == {"status_code": 403}
        assert result.is_structured

    def test_flat_failure_dict(self):
        data = {"status_code": 500, "body": {"error": "Internal Server Error"}}
        result = normalize(data)
        assert result.actual["status_code"] == 500
        assert result.is_structured

    def test_contract_tester_single_failure(self):
        data = {
            "failures": [
                {
                    "test_name": "GET /items",
                    "expected": {"status_code": 200},
                    "actual": {"status_code": 500},
                }
            ]
        }
        result = normalize(data)
        assert result.test_name == "GET /items"

    def test_contract_tester_multiple_failures(self):
        data = {
            "failures": [
                {"expected": {"status_code": 200}, "actual": {"status_code": 500}},
                {"expected": {"status_code": 201}, "actual": {"status_code": 400}},
            ]
        }
        result = normalize(data)
        assert result.test_name == "multiple failures"

    def test_raw_text_fallback(self):
        data = {"raw_text": "connection error"}
        result = normalize(data)
        assert not result.is_structured
        assert result.raw_text == "connection error"


class TestNormalizeBatch:
    def test_batch_from_failures_list(self):
        data = {
            "failures": [
                {"expected": {"status_code": 200}, "actual": {"status_code": 403}},
                {"expected": {"status_code": 200}, "actual": {"status_code": 403}},
            ]
        }
        results = normalize_batch(data)
        assert len(results) == 2
        assert all(isinstance(r, FailureInput) for r in results)

    def test_batch_from_single_failure(self):
        data = {"status_code": 500, "body": {"error": "fail"}}
        results = normalize_batch(data)
        assert len(results) == 1
