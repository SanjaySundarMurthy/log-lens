"""Tests for log_lens.parsers.json_parser."""

from __future__ import annotations

from log_lens.models import LogLevel
from log_lens.parsers.json_parser import is_json_log, parse_json_line


class TestIsJsonLog:
    def test_valid_json(self):
        assert is_json_log('{"level": "INFO", "message": "test"}') is True

    def test_not_json(self):
        assert is_json_log("2024-01-15 INFO test") is False
        assert is_json_log("") is False

    def test_json_array(self):
        assert is_json_log("[1, 2, 3]") is False

    def test_whitespace(self):
        assert is_json_log('  {"level": "INFO"}  ') is True


class TestParseJsonLine:
    def test_basic(self):
        line = '{"timestamp": "2024-01-15T10:30:00Z", "level": "INFO", "message": "Server started"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.level == LogLevel.INFO
        assert entry.message == "Server started"
        assert entry.timestamp is not None

    def test_iso_timestamp(self):
        line = '{"timestamp": "2024-01-15T10:30:00.123Z", "level": "ERROR", "message": "fail"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.timestamp.year == 2024
        assert entry.timestamp.month == 1

    def test_epoch_timestamp(self):
        line = '{"ts": 1705312200, "level": "INFO", "msg": "test"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.timestamp is not None

    def test_epoch_ms_timestamp(self):
        line = '{"timestamp": 1705312200000, "level": "INFO", "message": "test"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.timestamp is not None

    def test_level_aliases(self):
        for level_str, expected in [("warning", LogLevel.WARN), ("err", LogLevel.ERROR), ("critical", LogLevel.FATAL)]:
            line = f'{{"level": "{level_str}", "message": "test"}}'
            entry = parse_json_line(line)
            assert entry is not None
            assert entry.level == expected

    def test_different_field_names(self):
        line = '{"time": "2024-01-15T10:30:00Z", "severity": "ERROR", "msg": "fail", "service": "api"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.level == LogLevel.ERROR
        assert entry.message == "fail"

    def test_source_extraction(self):
        line = '{"level": "INFO", "message": "test", "service": "payment-api"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.source == "payment-api"

    def test_extra_fields(self):
        line = '{"level": "ERROR", "message": "fail", "request_id": "abc-123", "duration_ms": 42}'
        entry = parse_json_line(line)
        assert entry is not None
        assert "request_id" in entry.fields

    def test_invalid_json(self):
        assert parse_json_line("not json") is None
        assert parse_json_line("{broken") is None

    def test_non_dict_json(self):
        assert parse_json_line("[1, 2, 3]") is None
        assert parse_json_line('"hello"') is None

    def test_line_number(self):
        line = '{"level": "INFO", "message": "test"}'
        entry = parse_json_line(line, source="app.log", line_number=42)
        assert entry.line_number == 42
        assert entry.source == "app.log"

    def test_no_message_fallback(self):
        line = '{"level": "INFO", "custom_key": "custom_value"}'
        entry = parse_json_line(line)
        assert entry is not None
        # Should have some message (fallback concatenation)

    def test_missing_level(self):
        line = '{"timestamp": "2024-01-15T10:30:00Z", "message": "no level"}'
        entry = parse_json_line(line)
        assert entry is not None
        assert entry.level == LogLevel.UNKNOWN
