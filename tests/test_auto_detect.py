"""Tests for log_lens.parsers.auto — auto-detection and file parsing."""

from __future__ import annotations

import tempfile
from pathlib import Path

from log_lens.models import LogFormat
from log_lens.parsers.auto import collect_log_files, detect_format, parse_file, parse_files

JSON_CONTENT = '{"timestamp":"2024-01-15T10:00:00Z","level":"INFO","message":"hello"}\n{"timestamp":"2024-01-15T10:01:00Z","level":"ERROR","message":"fail"}\n'
APACHE_CONTENT = '192.168.1.1 - - [15/Jun/2024:08:00:01 +0000] "GET /api HTTP/1.1" 200 100 "-" "Mozilla/5.0"\n'
SYSLOG_CONTENT = 'Jun 15 08:00:00 host app[123]: INFO test message\n'
COMMON_CONTENT = '2024-06-15 08:00:00.000 INFO [main] Application started\n'


class TestDetectFormat:
    def test_json(self):
        lines = ['{"level":"INFO","message":"test"}', '{"level":"ERROR","message":"fail"}']
        assert detect_format(lines) == LogFormat.JSON

    def test_apache(self):
        lines = ['192.168.1.1 - - [15/Jun/2024:08:00:01 +0000] "GET / HTTP/1.1" 200 100 "-" "Mozilla/5.0"']
        assert detect_format(lines) == LogFormat.APACHE

    def test_syslog(self):
        lines = ['Jun 15 08:00:00 host app[123]: INFO test']
        assert detect_format(lines) == LogFormat.SYSLOG

    def test_common(self):
        lines = ['2024-06-15 08:00:00.000 INFO [main] App started']
        assert detect_format(lines) == LogFormat.COMMON

    def test_empty(self):
        assert detect_format([]) == LogFormat.UNKNOWN

    def test_blank_lines_skipped(self):
        lines = ['', '  ', '{"level":"INFO","message":"test"}']
        assert detect_format(lines) == LogFormat.JSON

    def test_majority_vote(self):
        lines = [
            '{"level":"INFO","message":"1"}',
            '{"level":"INFO","message":"2"}',
            '2024-01-01 INFO test',  # one common line
        ]
        assert detect_format(lines) == LogFormat.JSON


class TestParseFile:
    def test_json_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "app.log"
            f.write_text(JSON_CONTENT, encoding="utf-8")
            entries, fmt, total, failed = parse_file(str(f))
            assert fmt == LogFormat.JSON
            assert len(entries) == 2
            assert total == 2
            assert failed == 0

    def test_apache_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "access.log"
            f.write_text(APACHE_CONTENT, encoding="utf-8")
            entries, fmt, total, failed = parse_file(str(f))
            assert fmt == LogFormat.APACHE
            assert len(entries) >= 1

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "empty.log"
            f.write_text("", encoding="utf-8")
            entries, fmt, total, failed = parse_file(str(f))
            assert len(entries) == 0

    def test_nonexistent_file(self):
        entries, fmt, total, failed = parse_file("/nonexistent/file.log")
        assert len(entries) == 0

    def test_forced_format(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "app.log"
            f.write_text(JSON_CONTENT, encoding="utf-8")
            entries, fmt, total, failed = parse_file(str(f), fmt=LogFormat.JSON)
            assert fmt == LogFormat.JSON

    def test_blank_lines_skipped(self):
        content = '{"level":"INFO","message":"a"}\n\n\n{"level":"ERROR","message":"b"}\n'
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "app.log"
            f.write_text(content, encoding="utf-8")
            entries, _, total, _ = parse_file(str(f))
            assert total == 2  # blanks not counted

    def test_failed_lines_counted(self):
        content = '{"level":"INFO","message":"ok"}\nnot json at all\n'
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "app.log"
            f.write_text(content, encoding="utf-8")
            entries, _, total, failed = parse_file(str(f))
            assert len(entries) == 1
            assert failed == 1


class TestParseFiles:
    def test_multiple_files(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.log").write_text(JSON_CONTENT, encoding="utf-8")
            (Path(d) / "b.log").write_text(JSON_CONTENT, encoding="utf-8")
            entries, fmt, total, failed, files = parse_files([str(Path(d) / "a.log"), str(Path(d) / "b.log")])
            assert len(entries) == 4
            assert len(files) == 2


class TestCollectLogFiles:
    def test_single_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "app.log"
            f.write_text("test", encoding="utf-8")
            files = collect_log_files(str(f))
            assert len(files) == 1

    def test_directory(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.log").write_text("a", encoding="utf-8")
            (Path(d) / "b.json").write_text("b", encoding="utf-8")
            (Path(d) / "c.txt").write_text("c", encoding="utf-8")
            files = collect_log_files(d)
            assert len(files) >= 3

    def test_empty_dir(self):
        with tempfile.TemporaryDirectory() as d:
            files = collect_log_files(d)
            assert len(files) == 0

    def test_nonexistent_path(self):
        files = collect_log_files("/nonexistent/path")
        assert len(files) == 0

    def test_ignores_non_log_extensions(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "app.log").write_text("log", encoding="utf-8")
            (Path(d) / "image.png").write_text("png", encoding="utf-8")
            (Path(d) / "data.csv").write_text("csv", encoding="utf-8")
            files = collect_log_files(d)
            assert any("app.log" in f for f in files)
            assert not any("image.png" in f for f in files)
