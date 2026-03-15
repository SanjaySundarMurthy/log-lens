"""Tests for log_lens.output.console — Rich terminal rendering (no-crash tests)."""

from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
from unittest.mock import patch

from rich.console import Console

from log_lens.models import (
    Anomaly,
    ErrorCluster,
    HttpStats,
    LogAnalysis,
    LogFormat,
    LogLevel,
)
from log_lens.output import console as console_mod
from log_lens.output.console import render_analysis


def _analysis(**overrides) -> LogAnalysis:
    defaults = dict(
        total_lines=100,
        parsed_lines=95,
        failed_lines=5,
        format_detected=LogFormat.JSON,
        time_start=datetime(2024, 6, 15, 8, 0, 0, tzinfo=timezone.utc),
        time_end=datetime(2024, 6, 15, 12, 0, 0, tzinfo=timezone.utc),
        level_counts={
            LogLevel.INFO: 60,
            LogLevel.WARN: 20,
            LogLevel.ERROR: 10,
            LogLevel.DEBUG: 5,
        },
        events_per_hour={"2024-06-15 08": 30, "2024-06-15 09": 25, "2024-06-15 10": 20, "2024-06-15 11": 20},
        error_clusters=[
            ErrorCluster(
                pattern="Connection timeout",
                count=5,
                level=LogLevel.ERROR,
                first_seen=datetime(2024, 6, 15, 9, 0, tzinfo=timezone.utc),
                last_seen=datetime(2024, 6, 15, 11, 0, tzinfo=timezone.utc),
                samples=["Connection timeout to db-primary"],
            ),
        ],
        http_stats=HttpStats(
            total_requests=80,
            status_codes={200: 60, 404: 10, 500: 10},
            methods={"GET": 50, "POST": 30},
            endpoints={"/api/users": 40, "/api/health": 20},
            latencies_ms=[10.0, 20.0, 50.0, 100.0, 200.0],
        ),
        anomalies=[
            Anomaly(
                timestamp=datetime(2024, 6, 15, 10, 0, tzinfo=timezone.utc),
                description="Volume spike",
                severity="high",
                metric="volume",
                value=50.0,
                baseline=20.0,
            ),
        ],
        source_files=["app.log"],
    )
    defaults.update(overrides)
    return LogAnalysis(**defaults)


def _render_capture(analysis: LogAnalysis) -> str:
    """Render analysis while capturing output via patched console."""
    buf = StringIO()
    fake_console = Console(file=buf, width=120)
    with patch.object(console_mod, "console", fake_console):
        render_analysis(analysis)
    return buf.getvalue()


class TestRenderAnalysis:
    """Smoke tests — verify render_analysis doesn't crash for various inputs."""

    def test_full_analysis(self):
        output = _render_capture(_analysis())
        assert len(output) > 0

    def test_no_http(self):
        output = _render_capture(_analysis(http_stats=None))
        assert len(output) > 0

    def test_no_anomalies(self):
        output = _render_capture(_analysis(anomalies=[]))
        assert len(output) > 0

    def test_no_errors(self):
        output = _render_capture(_analysis(error_clusters=[]))
        assert len(output) > 0

    def test_empty_analysis(self):
        a = LogAnalysis(total_lines=0, parsed_lines=0, failed_lines=0)
        output = _render_capture(a)
        assert len(output) > 0

    def test_contains_health_info(self):
        output = _render_capture(_analysis())
        assert any(g in output for g in ("A+", "A", "B", "C", "D", "F"))

    def test_large_counts(self):
        a = _analysis(level_counts={LogLevel.INFO: 1_000_000, LogLevel.ERROR: 500_000})
        a.total_lines = 1_500_000
        a.parsed_lines = 1_500_000
        output = _render_capture(a)
        assert len(output) > 0

    def test_only_errors(self):
        a = _analysis(level_counts={LogLevel.ERROR: 100})
        a.total_lines = 100
        a.parsed_lines = 100
        output = _render_capture(a)
        assert len(output) > 0
