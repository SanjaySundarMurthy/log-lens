"""Tests for log_lens.parsers.apache."""

from __future__ import annotations

import pytest

from log_lens.models import LogLevel
from log_lens.parsers.apache import is_apache_log, parse_apache_line

SAMPLE_COMBINED = '192.168.1.10 - - [15/Jun/2024:08:00:01 +0000] "GET /api/users HTTP/1.1" 200 1245 "https://app.example.com" "Mozilla/5.0"'
SAMPLE_WITH_DURATION = '10.0.0.1 - - [15/Jun/2024:08:00:01 +0000] "GET /api/users HTTP/1.1" 200 1245 "-" "Mozilla/5.0" 0.042'
SAMPLE_404 = '192.168.1.20 - - [15/Jun/2024:08:02:00 +0000] "GET /api/missing HTTP/1.1" 404 89 "-" "Mozilla/5.0" 0.005'
SAMPLE_500 = '192.168.1.40 - - [15/Jun/2024:08:04:00 +0000] "POST /api/payments HTTP/1.1" 500 120 "-" "Mozilla/5.0" 5.000'


class TestIsApacheLog:
    def test_combined(self):
        assert is_apache_log(SAMPLE_COMBINED) is True

    def test_with_duration(self):
        assert is_apache_log(SAMPLE_WITH_DURATION) is True

    def test_not_apache(self):
        assert is_apache_log('{"level": "INFO"}') is False
        assert is_apache_log("2024-01-15 INFO test") is False
        assert is_apache_log("") is False


class TestParseApacheLine:
    def test_combined_format(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert entry is not None
        assert entry.fields["method"] == "GET"
        assert entry.fields["path"] == "/api/users"
        assert entry.fields["status"] == 200
        assert entry.fields["ip"] == "192.168.1.10"
        assert entry.timestamp is not None

    def test_status_200_is_info(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert entry.level == LogLevel.INFO

    def test_status_404_is_warn(self):
        entry = parse_apache_line(SAMPLE_404)
        assert entry.level == LogLevel.WARN
        assert entry.fields["status"] == 404

    def test_status_500_is_error(self):
        entry = parse_apache_line(SAMPLE_500)
        assert entry.level == LogLevel.ERROR
        assert entry.fields["status"] == 500

    def test_duration_parsed(self):
        entry = parse_apache_line(SAMPLE_WITH_DURATION)
        assert entry is not None
        assert entry.fields["duration_ms"] == pytest.approx(42.0, abs=0.1)

    def test_response_size(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert entry.fields["size"] == 1245

    def test_message_format(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert "GET" in entry.message
        assert "/api/users" in entry.message
        assert "200" in entry.message

    def test_invalid_line(self):
        assert parse_apache_line("not an access log") is None

    def test_line_number_and_source(self):
        entry = parse_apache_line(SAMPLE_COMBINED, source="access.log", line_number=10)
        assert entry.line_number == 10
        assert entry.source == "access.log"

    def test_user_agent(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert entry is not None
        assert "Mozilla" in entry.fields.get("user_agent", "")

    def test_referer(self):
        entry = parse_apache_line(SAMPLE_COMBINED)
        assert "example.com" in entry.fields.get("referer", "")

    def test_post_method(self):
        entry = parse_apache_line(SAMPLE_500)
        assert entry.fields["method"] == "POST"

    def test_dash_size(self):
        line = '10.0.0.1 - - [15/Jun/2024:08:00:01 +0000] "HEAD /health HTTP/1.1" 200 - "-" "curl/8.0"'
        entry = parse_apache_line(line)
        assert entry is not None
        assert entry.fields["size"] == 0
