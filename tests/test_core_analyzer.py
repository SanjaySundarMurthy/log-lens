"""Tests for log_lens.analyzers.core — orchestrator and level/timeline analysis."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from log_lens.analyzers.core import _count_levels, _events_per_hour, analyze
from log_lens.models import LogAnalysis, LogEntry, LogLevel


def _ts(h: int = 10, m: int = 0, s: int = 0) -> datetime:
    return datetime(2024, 6, 15, h, m, s, tzinfo=timezone.utc)


def _entry(level: LogLevel = LogLevel.INFO, ts: datetime | None = None, msg: str = "test") -> LogEntry:
    return LogEntry(timestamp=ts or _ts(), level=level, message=msg, raw=msg)


class TestCountLevels:
    def test_basic(self):
        entries = [_entry(LogLevel.INFO), _entry(LogLevel.ERROR), _entry(LogLevel.INFO)]
        counts = _count_levels(entries)
        assert counts[LogLevel.INFO] == 2
        assert counts[LogLevel.ERROR] == 1

    def test_empty(self):
        counts = _count_levels([])
        assert sum(counts.values()) == 0

    def test_all_levels(self):
        levels = [LogLevel.TRACE, LogLevel.DEBUG, LogLevel.INFO, LogLevel.WARN, LogLevel.ERROR, LogLevel.FATAL]
        entries = [_entry(lv) for lv in levels]
        counts = _count_levels(entries)
        for lv in levels:
            assert counts[lv] == 1


class TestEventsPerHour:
    def test_single_hour(self):
        entries = [_entry(ts=_ts(10, 0)), _entry(ts=_ts(10, 30)), _entry(ts=_ts(10, 59))]
        eph = _events_per_hour(entries)
        assert len(eph) == 1
        assert list(eph.values())[0] == 3

    def test_multiple_hours(self):
        entries = [_entry(ts=_ts(10, 0)), _entry(ts=_ts(11, 0)), _entry(ts=_ts(12, 0))]
        eph = _events_per_hour(entries)
        assert len(eph) == 3

    def test_no_timestamp(self):
        entries = [LogEntry(level=LogLevel.INFO, message="test")]
        eph = _events_per_hour(entries)
        assert len(eph) == 0


class TestAnalyze:
    def test_basic_analysis(self):
        entries = [
            _entry(LogLevel.INFO, _ts(10, 0), "started"),
            _entry(LogLevel.INFO, _ts(10, 5), "processing"),
            _entry(LogLevel.ERROR, _ts(10, 10), "Connection timeout"),
            _entry(LogLevel.ERROR, _ts(10, 15), "Connection timeout"),
            _entry(LogLevel.WARN, _ts(10, 20), "High memory"),
        ]
        result = analyze(entries, total_lines=5, failed_lines=0)
        assert isinstance(result, LogAnalysis)
        assert result.total_lines == 5
        assert result.parsed_lines == 5
        assert result.error_count == 2
        assert result.warn_count == 1

    def test_time_range(self):
        entries = [_entry(ts=_ts(8, 0)), _entry(ts=_ts(12, 0))]
        result = analyze(entries, total_lines=2, failed_lines=0)
        assert result.time_start is not None
        assert result.time_end is not None
        assert result.duration is not None
        assert result.duration.total_seconds() == 4 * 3600

    def test_empty(self):
        result = analyze([], total_lines=0, failed_lines=0)
        assert result.parsed_lines == 0
        assert result.health_score >= 95

    def test_health_score_degrades_with_errors(self):
        entries = [_entry(LogLevel.ERROR, _ts(10, i)) for i in range(30)]
        entries += [_entry(LogLevel.INFO, _ts(11, i)) for i in range(30)]
        result = analyze(entries, total_lines=60, failed_lines=0)
        assert result.health_score < 80
        assert result.error_rate == pytest.approx(50.0)  # percentage

    def test_health_grade(self):
        result = analyze([], total_lines=0, failed_lines=0)
        assert result.health_grade in ("A+", "A", "B", "C", "D", "F")

    def test_events_per_second(self):
        entries = [_entry(ts=_ts(10, 0)), _entry(ts=_ts(10, 0, 1))]
        result = analyze(entries, total_lines=2, failed_lines=0)
        assert result.events_per_second > 0

    def test_parse_rate(self):
        entries = [_entry()]
        result = analyze(entries, total_lines=10, failed_lines=9)
        assert result.parse_rate == pytest.approx(10.0)  # 10% as percentage
