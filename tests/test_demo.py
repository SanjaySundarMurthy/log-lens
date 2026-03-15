"""Tests for log_lens.demo — demo data generation and validation."""

from __future__ import annotations

from log_lens.demo import DEMOS
from log_lens.models import LogLevel
from log_lens.parsers.apache import parse_apache_line
from log_lens.parsers.common import parse_common_line
from log_lens.parsers.json_parser import parse_json_line
from log_lens.parsers.syslog_parser import parse_syslog_line


class TestDemos:
    def test_all_types_exist(self):
        assert "json" in DEMOS
        assert "apache" in DEMOS
        assert "syslog" in DEMOS
        assert "common" in DEMOS

    def test_each_entry_has_filename_and_content(self):
        for key, (filename, content) in DEMOS.items():
            assert len(filename) > 0
            assert len(content) > 0

    def test_json_lines_parseable(self):
        _filename, content = DEMOS["json"]
        lines = content.strip().split("\n")
        assert len(lines) > 10
        parsed = 0
        for line in lines:
            entry = parse_json_line(line, 0)
            if entry is not None:
                parsed += 1
        assert parsed == len(lines)

    def test_apache_lines_parseable(self):
        _filename, content = DEMOS["apache"]
        lines = content.strip().split("\n")
        assert len(lines) > 5
        parsed = 0
        for line in lines:
            entry = parse_apache_line(line, 0)
            if entry is not None:
                parsed += 1
        assert parsed == len(lines)

    def test_syslog_lines_parseable(self):
        _filename, content = DEMOS["syslog"]
        lines = content.strip().split("\n")
        assert len(lines) > 5
        parsed = 0
        for line in lines:
            entry = parse_syslog_line(line, 0)
            if entry is not None:
                parsed += 1
        assert parsed == len(lines)

    def test_common_lines_parseable(self):
        _filename, content = DEMOS["common"]
        lines = content.strip().split("\n")
        assert len(lines) > 5
        parsed = 0
        for line in lines:
            entry = parse_common_line(line, 0)
            if entry is not None:
                parsed += 1
        assert parsed == len(lines)

    def test_json_has_errors(self):
        _filename, content = DEMOS["json"]
        lines = content.strip().split("\n")
        error_found = False
        for line in lines:
            entry = parse_json_line(line, 0)
            if entry and entry.level in (LogLevel.ERROR, LogLevel.FATAL):
                error_found = True
                break
        assert error_found, "Demo JSON logs should include error entries"

    def test_filenames_have_extensions(self):
        for key, (filename, _content) in DEMOS.items():
            assert "." in filename
