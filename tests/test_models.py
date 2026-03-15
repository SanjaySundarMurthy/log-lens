"""Tests for log_lens.models."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from log_lens.models import (
    LEVEL_COLORS,
    LEVEL_ICONS,
    LEVEL_SEVERITY,
    Anomaly,
    ErrorCluster,
    HttpStats,
    LogAnalysis,
    LogEntry,
    LogFormat,
    LogLevel,
    normalize_level,
)

# ─── LogLevel ────────────────────────────────────────────────────────

class TestLogLevel:
    def test_values(self):
        assert LogLevel.TRACE.value == "TRACE"
        assert LogLevel.DEBUG.value == "DEBUG"
        assert LogLevel.INFO.value == "INFO"
        assert LogLevel.WARN.value == "WARN"
        assert LogLevel.ERROR.value == "ERROR"
        assert LogLevel.FATAL.value == "FATAL"
        assert LogLevel.UNKNOWN.value == "UNKNOWN"

    def test_str_enum(self):
        assert isinstance(LogLevel.INFO, str)
        assert LogLevel.INFO == "INFO"


class TestLogFormat:
    def test_values(self):
        assert LogFormat.JSON.value == "JSON"
        assert LogFormat.APACHE.value == "Apache/Nginx"
        assert LogFormat.SYSLOG.value == "Syslog"
        assert LogFormat.COMMON.value == "Common Text"
        assert LogFormat.UNKNOWN.value == "Unknown"


class TestLevelMaps:
    def test_severity_ordering(self):
        assert LEVEL_SEVERITY[LogLevel.TRACE] < LEVEL_SEVERITY[LogLevel.DEBUG]
        assert LEVEL_SEVERITY[LogLevel.DEBUG] < LEVEL_SEVERITY[LogLevel.INFO]
        assert LEVEL_SEVERITY[LogLevel.INFO] < LEVEL_SEVERITY[LogLevel.WARN]
        assert LEVEL_SEVERITY[LogLevel.WARN] < LEVEL_SEVERITY[LogLevel.ERROR]
        assert LEVEL_SEVERITY[LogLevel.ERROR] < LEVEL_SEVERITY[LogLevel.FATAL]

    def test_all_levels_have_colors(self):
        for level in LogLevel:
            assert level in LEVEL_COLORS

    def test_all_levels_have_icons(self):
        for level in LogLevel:
            assert level in LEVEL_ICONS


# ─── normalize_level ─────────────────────────────────────────────────

class TestNormalizeLevel:
    def test_standard_levels(self):
        assert normalize_level("INFO") == LogLevel.INFO
        assert normalize_level("ERROR") == LogLevel.ERROR
        assert normalize_level("WARN") == LogLevel.WARN
        assert normalize_level("DEBUG") == LogLevel.DEBUG

    def test_case_insensitive(self):
        assert normalize_level("info") == LogLevel.INFO
        assert normalize_level("Error") == LogLevel.ERROR
        assert normalize_level("WARNING") == LogLevel.WARN

    def test_aliases(self):
        assert normalize_level("warning") == LogLevel.WARN
        assert normalize_level("err") == LogLevel.ERROR
        assert normalize_level("critical") == LogLevel.FATAL
        assert normalize_level("crit") == LogLevel.FATAL
        assert normalize_level("emerg") == LogLevel.FATAL
        assert normalize_level("notice") == LogLevel.INFO
        assert normalize_level("information") == LogLevel.INFO

    def test_unknown(self):
        assert normalize_level("banana") == LogLevel.UNKNOWN
        assert normalize_level("") == LogLevel.UNKNOWN

    def test_whitespace(self):
        assert normalize_level("  INFO  ") == LogLevel.INFO


# ─── LogEntry ────────────────────────────────────────────────────────

class TestLogEntry:
    def test_defaults(self):
        entry = LogEntry()
        assert entry.timestamp is None
        assert entry.level == LogLevel.UNKNOWN
        assert entry.message == ""
        assert entry.is_error is False

    def test_is_error(self):
        assert LogEntry(level=LogLevel.ERROR).is_error is True
        assert LogEntry(level=LogLevel.FATAL).is_error is True
        assert LogEntry(level=LogLevel.WARN).is_error is False
        assert LogEntry(level=LogLevel.INFO).is_error is False

    def test_severity(self):
        entry = LogEntry(level=LogLevel.ERROR)
        assert entry.severity == LEVEL_SEVERITY[LogLevel.ERROR]


# ─── ErrorCluster ────────────────────────────────────────────────────

class TestErrorCluster:
    def test_basic(self):
        c = ErrorCluster(pattern="Connection timeout", count=5)
        assert c.count == 5
        assert c.duration is None

    def test_duration(self):
        c = ErrorCluster(
            pattern="test",
            count=1,
            first_seen=datetime(2024, 1, 1, 8, 0),
            last_seen=datetime(2024, 1, 1, 9, 0),
        )
        assert c.duration == timedelta(hours=1)


# ─── HttpStats ───────────────────────────────────────────────────────

class TestHttpStats:
    def test_empty(self):
        s = HttpStats()
        assert s.avg_latency == 0.0
        assert s.p50_latency == 0.0
        assert s.p95_latency == 0.0
        assert s.p99_latency == 0.0
        assert s.success_rate == 0.0
        assert s.error_rate == 0.0

    def test_latency_percentiles(self):
        s = HttpStats(latencies_ms=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        assert s.avg_latency == 55.0
        assert s.p50_latency == pytest.approx(55.0, abs=1)
        assert s.p95_latency > 90
        assert s.p99_latency > 95

    def test_status_counts(self):
        s = HttpStats(
            total_requests=100,
            status_codes={200: 80, 301: 5, 404: 10, 500: 5},
        )
        assert s.success_count == 85
        assert s.client_error_count == 10
        assert s.server_error_count == 5
        assert s.success_rate == 85.0
        assert s.error_rate == 5.0

    def test_top_endpoints(self):
        s = HttpStats(endpoints={"/api/users": 50, "/api/products": 30, "/api/orders": 20})
        top = s.top_endpoints
        assert top[0] == ("/api/users", 50)
        assert len(top) == 3


# ─── Anomaly ─────────────────────────────────────────────────────────

class TestAnomaly:
    def test_deviation(self):
        a = Anomaly(timestamp="2024-01-01 08:00", description="test", severity="high", metric="volume", value=100, baseline=25)
        assert a.deviation == 4.0

    def test_zero_baseline(self):
        a = Anomaly(timestamp="x", description="x", severity="low", metric="x", value=50, baseline=0)
        assert a.deviation == 0.0


# ─── LogAnalysis ─────────────────────────────────────────────────────

class TestLogAnalysis:
    def test_defaults(self):
        a = LogAnalysis()
        assert a.total_lines == 0
        assert a.parsed_lines == 0
        assert a.error_count == 0
        assert a.error_rate == 0.0
        assert a.health_score == 100
        assert a.health_grade == "A+"

    def test_error_rate(self):
        a = LogAnalysis(parsed_lines=100, level_counts={"ERROR": 10, "FATAL": 2})
        assert a.error_count == 12
        assert a.error_rate == 12.0

    def test_health_score_high_errors(self):
        a = LogAnalysis(parsed_lines=100, level_counts={"ERROR": 30})
        assert a.health_score < 50

    def test_health_score_fatals(self):
        a = LogAnalysis(parsed_lines=100, level_counts={"INFO": 90, "FATAL": 10})
        assert a.health_score < 80

    def test_health_grade_mapping(self):
        assert LogAnalysis(parsed_lines=1, level_counts={"INFO": 1}).health_grade == "A+"
        # High error = bad grade
        a = LogAnalysis(
            parsed_lines=100,
            level_counts={"ERROR": 50},
            anomalies=[
                Anomaly(timestamp="x", description="x", severity="critical", metric="x", value=1, baseline=1),
                Anomaly(timestamp="x", description="x", severity="critical", metric="x", value=1, baseline=1),
                Anomaly(timestamp="x", description="x", severity="critical", metric="x", value=1, baseline=1),
                Anomaly(timestamp="x", description="x", severity="critical", metric="x", value=1, baseline=1),
            ],
        )
        assert a.health_grade == "F"

    def test_duration_str(self):
        a = LogAnalysis(
            time_start=datetime(2024, 1, 1, 8, 0),
            time_end=datetime(2024, 1, 1, 9, 30),
        )
        assert "1h" in a.duration_str
        assert "30m" in a.duration_str

    def test_duration_str_seconds(self):
        a = LogAnalysis(
            time_start=datetime(2024, 1, 1, 8, 0, 0),
            time_end=datetime(2024, 1, 1, 8, 0, 45),
        )
        assert "45s" in a.duration_str

    def test_duration_str_na(self):
        assert LogAnalysis().duration_str == "N/A"

    def test_events_per_second(self):
        a = LogAnalysis(
            parsed_lines=3600,
            time_start=datetime(2024, 1, 1, 8, 0),
            time_end=datetime(2024, 1, 1, 9, 0),
        )
        assert a.events_per_second == 1.0

    def test_parse_rate(self):
        a = LogAnalysis(total_lines=100, parsed_lines=95)
        assert a.parse_rate == 95.0

    def test_grade_color(self):
        assert LogAnalysis(parsed_lines=1, level_counts={"INFO": 1}).grade_color == "green"
