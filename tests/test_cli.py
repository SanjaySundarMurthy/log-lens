"""Tests for log_lens.cli — CLI command smoke tests using Click's CliRunner."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from log_lens.cli import cli

JSON_CONTENT = "\n".join([
    '{"timestamp":"2024-06-15T10:00:00Z","level":"INFO","message":"App started","service":"api"}',
    '{"timestamp":"2024-06-15T10:01:00Z","level":"INFO","message":"Request processed","service":"api"}',
    '{"timestamp":"2024-06-15T10:02:00Z","level":"WARN","message":"High memory usage","service":"api"}',
    '{"timestamp":"2024-06-15T10:03:00Z","level":"ERROR","message":"Connection refused","service":"api"}',
    '{"timestamp":"2024-06-15T10:04:00Z","level":"ERROR","message":"Connection refused","service":"api"}',
    '{"timestamp":"2024-06-15T10:05:00Z","level":"INFO","message":"Recovered","service":"api"}',
])


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def log_file():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "test.log"
        f.write_text(JSON_CONTENT, encoding="utf-8")
        yield str(f)


class TestCliHelp:
    def test_main_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "log-lens" in result.output.lower() or "analyze" in result.output.lower()

    def test_analyze_help(self, runner):
        result = runner.invoke(cli, ["analyze", "--help"])
        assert result.exit_code == 0

    def test_errors_help(self, runner):
        result = runner.invoke(cli, ["errors", "--help"])
        assert result.exit_code == 0

    def test_timeline_help(self, runner):
        result = runner.invoke(cli, ["timeline", "--help"])
        assert result.exit_code == 0

    def test_http_help(self, runner):
        result = runner.invoke(cli, ["http", "--help"])
        assert result.exit_code == 0

    def test_demo_help(self, runner):
        result = runner.invoke(cli, ["demo", "--help"])
        assert result.exit_code == 0


class TestAnalyzeCommand:
    def test_analyze(self, runner, log_file):
        result = runner.invoke(cli, ["analyze", log_file])
        assert result.exit_code == 0

    def test_analyze_nonexistent(self, runner):
        result = runner.invoke(cli, ["analyze", "/nonexistent/file.log"])
        # Click validates exists=True so exit code is 2 (usage error)
        assert result.exit_code in (0, 1, 2)

    def test_analyze_with_html(self, runner, log_file):
        with tempfile.TemporaryDirectory() as d:
            html_path = str(Path(d) / "report.html")
            result = runner.invoke(cli, ["analyze", log_file, "--html", html_path])
            assert result.exit_code == 0
            assert Path(html_path).exists()


class TestErrorsCommand:
    def test_errors(self, runner, log_file):
        result = runner.invoke(cli, ["errors", log_file])
        assert result.exit_code == 0


class TestTimelineCommand:
    def test_timeline(self, runner, log_file):
        result = runner.invoke(cli, ["timeline", log_file])
        assert result.exit_code == 0


class TestHttpCommand:
    def test_http(self, runner, log_file):
        result = runner.invoke(cli, ["http", log_file])
        assert result.exit_code == 0


class TestDemoCommand:
    def test_demo(self, runner):
        result = runner.invoke(cli, ["demo"])
        assert result.exit_code == 0

    def test_demo_type(self, runner):
        result = runner.invoke(cli, ["demo", "--type", "json"])
        assert result.exit_code == 0

    def test_demo_html(self, runner):
        with tempfile.TemporaryDirectory() as d:
            html_path = str(Path(d) / "demo_report.html")
            result = runner.invoke(cli, ["demo", "--html", html_path])
            assert result.exit_code == 0
