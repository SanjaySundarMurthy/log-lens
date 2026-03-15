"""Tests for log_lens.parsers.syslog_parser."""

from __future__ import annotations

from log_lens.models import LogLevel
from log_lens.parsers.syslog_parser import is_syslog, parse_syslog_line

SAMPLE_BSD = 'Jun 15 08:00:00 web-prod-01 nginx[1234]: INFO Server started on port 443'
SAMPLE_NO_PID = 'Jun 15 08:10:00 db-prod-01 postgres: WARN checkpoints are occurring too frequently'
SAMPLE_ERROR = 'Jun 15 08:20:00 app-prod-01 myapp[3456]: ERROR Connection refused to database'
SAMPLE_PRIORITY = '<134>Jun 15 08:00:00 hostname app: INFO message with priority'


class TestIsSyslog:
    def test_bsd_format(self):
        assert is_syslog(SAMPLE_BSD) is True

    def test_priority_format(self):
        assert is_syslog(SAMPLE_PRIORITY) is True

    def test_not_syslog(self):
        assert is_syslog('{"level": "INFO"}') is False
        assert is_syslog("") is False


class TestParseSyslogLine:
    def test_bsd_format(self):
        entry = parse_syslog_line(SAMPLE_BSD)
        assert entry is not None
        assert entry.level == LogLevel.INFO
        assert entry.timestamp is not None
        assert entry.fields["hostname"] == "web-prod-01"
        assert entry.fields["app"] == "nginx"
        assert entry.fields["pid"] == 1234

    def test_no_pid(self):
        entry = parse_syslog_line(SAMPLE_NO_PID)
        assert entry is not None
        assert entry.level == LogLevel.WARN
        assert "pid" not in entry.fields

    def test_error_level(self):
        entry = parse_syslog_line(SAMPLE_ERROR)
        assert entry is not None
        assert entry.level == LogLevel.ERROR

    def test_message_extracted(self):
        entry = parse_syslog_line(SAMPLE_BSD)
        assert "Server started" in entry.message

    def test_invalid_line(self):
        assert parse_syslog_line("not syslog at all") is None

    def test_source_from_app(self):
        entry = parse_syslog_line(SAMPLE_BSD)
        assert "nginx" in entry.source

    def test_line_number(self):
        entry = parse_syslog_line(SAMPLE_BSD, line_number=5)
        assert entry.line_number == 5

    def test_priority_format(self):
        entry = parse_syslog_line(SAMPLE_PRIORITY)
        assert entry is not None
        assert entry.level == LogLevel.INFO
