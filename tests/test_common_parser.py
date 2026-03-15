"""Tests for log_lens.parsers.common."""

from __future__ import annotations

from log_lens.models import LogLevel
from log_lens.parsers.common import is_common_log, parse_common_line

SAMPLE_BRACKETED_SRC = '2024-06-15 08:00:00.000 INFO [main] Application started'
SAMPLE_BRACKET_TS = '[2024-06-15 10:30:00] ERROR: Connection refused'
SAMPLE_LEVEL_FIRST = 'ERROR 2024-06-15 10:30:00 Connection refused'
SAMPLE_DASH_SEP = '2024-06-15 10:30:00 - ERROR - Something went wrong'
SAMPLE_SRC_DASH = '2024-06-15 08:00:00.000 ERROR main - Connection lost to DB'


class TestIsCommonLog:
    def test_pattern1(self):
        assert is_common_log(SAMPLE_BRACKETED_SRC) is True

    def test_pattern2(self):
        assert is_common_log(SAMPLE_BRACKET_TS) is True

    def test_pattern3(self):
        assert is_common_log(SAMPLE_LEVEL_FIRST) is True

    def test_pattern4(self):
        assert is_common_log(SAMPLE_DASH_SEP) is True

    def test_pattern5(self):
        assert is_common_log(SAMPLE_SRC_DASH) is True

    def test_not_common(self):
        assert is_common_log('{"level": "INFO"}') is False
        assert is_common_log("") is False
        assert is_common_log("just some random text") is False


class TestParseCommonLine:
    def test_pattern1_timestamp_level_source_message(self):
        entry = parse_common_line(SAMPLE_BRACKETED_SRC)
        assert entry is not None
        assert entry.level == LogLevel.INFO
        assert entry.timestamp is not None
        assert "Application started" in entry.message
        assert entry.source == "main"

    def test_pattern2_bracket_timestamp(self):
        entry = parse_common_line(SAMPLE_BRACKET_TS)
        assert entry is not None
        assert entry.level == LogLevel.ERROR
        assert "Connection refused" in entry.message

    def test_pattern3_level_first(self):
        entry = parse_common_line(SAMPLE_LEVEL_FIRST)
        assert entry is not None
        assert entry.level == LogLevel.ERROR

    def test_pattern4_dash_separated(self):
        entry = parse_common_line(SAMPLE_DASH_SEP)
        assert entry is not None
        assert entry.level == LogLevel.ERROR
        assert "Something went wrong" in entry.message

    def test_pattern5_source_dash(self):
        # Pattern 1 matches first (source bracket is optional), so
        # "main - Connection lost to DB" becomes the message.
        entry = parse_common_line(SAMPLE_SRC_DASH)
        assert entry is not None
        assert entry.level == LogLevel.ERROR
        assert "Connection lost" in entry.message

    def test_iso_timestamp(self):
        line = '2024-06-15T10:30:00.123Z INFO [app] Test'
        entry = parse_common_line(line)
        assert entry is not None
        assert entry.timestamp.year == 2024
        assert entry.timestamp.month == 6

    def test_invalid_line(self):
        assert parse_common_line("not a log line") is None
        assert parse_common_line("") is None

    def test_line_number(self):
        entry = parse_common_line(SAMPLE_BRACKETED_SRC, line_number=42)
        assert entry.line_number == 42

    def test_warn_level(self):
        line = '2024-06-15 08:00:00.000 WARN [db] Slow query'
        entry = parse_common_line(line)
        assert entry is not None
        assert entry.level == LogLevel.WARN

    def test_fatal_level(self):
        line = '2024-06-15 08:00:00.000 FATAL [main] Crash'
        entry = parse_common_line(line)
        assert entry is not None
        assert entry.level == LogLevel.FATAL

    def test_debug_level(self):
        line = '2024-06-15 08:00:00.000 DEBUG [cache] Hit'
        entry = parse_common_line(line)
        assert entry is not None
        assert entry.level == LogLevel.DEBUG
