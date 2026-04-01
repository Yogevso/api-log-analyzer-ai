"""Tests for the input parser."""

from api_log_analyzer.parser import parse_input


class TestParseInput:
    def test_valid_json_dict(self):
        raw = '{"status_code": 403, "body": {"error": "forbidden"}}'
        result = parse_input(raw)
        assert result == {"status_code": 403, "body": {"error": "forbidden"}}

    def test_valid_json_with_whitespace(self):
        raw = '  \n  {"key": "value"}  \n  '
        result = parse_input(raw)
        assert result == {"key": "value"}

    def test_json_array_becomes_raw(self):
        raw = '[1, 2, 3]'
        result = parse_input(raw)
        assert result == {"raw_text": "[1, 2, 3]"}

    def test_invalid_json_becomes_raw(self):
        raw = "ERROR: connection refused at 10.0.0.1:5432"
        result = parse_input(raw)
        assert result == {"raw_text": raw}

    def test_empty_string(self):
        result = parse_input("   ")
        assert result == {"raw_text": ""}
