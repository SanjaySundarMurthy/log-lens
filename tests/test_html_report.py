"""Tests for log_lens.output.html_report — HTML dashboard generation."""

from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from log_lens.models import (
    Anomaly,
    ErrorCluster,
    HttpStats,
    LogAnalysis,
    LogFormat,
    LogLevel,
)
from log_lens.output.html_report import export_html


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


def _export(analysis: LogAnalysis) -> str:
    """Export to a temp file and return the HTML content."""
    with tempfile.TemporaryDirectory() as d:
        path = str(Path(d) / "report.html")
        export_html(analysis, path)
        return Path(path).read_text(encoding="utf-8")


class TestExportHtml:
    def test_basic_output(self):
        html = _export(_analysis())
        assert "<!DOCTYPE html>" in html or "<html" in html
        assert "</html>" in html

    def test_contains_health_grade(self):
        html = _export(_analysis())
        assert any(g in html for g in ("A+", "A", "B", "C", "D", "F"))

    def test_contains_error_count(self):
        html = _export(_analysis())
        assert "10" in html

    def test_contains_level_distribution(self):
        html = _export(_analysis())
        assert "INFO" in html
        assert "ERROR" in html

    def test_contains_error_clusters(self):
        html = _export(_analysis())
        assert "Connection timeout" in html

    def test_contains_http_section(self):
        html = _export(_analysis())
        assert "200" in html
        assert "500" in html

    def test_contains_anomalies(self):
        html = _export(_analysis())
        assert "Volume spike" in html or "volume" in html.lower()

    def test_no_http_stats(self):
        html = _export(_analysis(http_stats=None))
        assert "<html" in html

    def test_no_anomalies(self):
        html = _export(_analysis(anomalies=[]))
        assert "<html" in html

    def test_no_error_clusters(self):
        html = _export(_analysis(error_clusters=[]))
        assert "<html" in html

    def test_minimal_analysis(self):
        a = LogAnalysis(total_lines=0, parsed_lines=0, failed_lines=0)
        html = _export(a)
        assert "<html" in html

    def test_creates_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / "report.html")
            export_html(_analysis(), path)
            assert Path(path).exists()
            assert Path(path).stat().st_size > 0
