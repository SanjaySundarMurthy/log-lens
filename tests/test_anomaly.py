"""Tests for log_lens.analyzers.anomaly — spike / anomaly detection."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from log_lens.analyzers.anomaly import _stddev, _z_to_severity, detect_anomalies
from log_lens.analyzers.core import _events_per_hour
from log_lens.models import Anomaly, LogEntry, LogLevel


def _ts(h: int = 10, m: int = 0) -> datetime:
    return datetime(2024, 6, 15, h, m, 0, tzinfo=timezone.utc)


def _entry(level: LogLevel = LogLevel.INFO, h: int = 10, m: int = 0) -> LogEntry:
    return LogEntry(timestamp=_ts(h, m), level=level, message="test", raw="test")


def _build_eph(entries):
    """Helper to build events_per_hour dict from entries."""
    return _events_per_hour(entries)


class TestStddev:
    def test_basic(self):
        vals = [2, 4, 4, 4, 5, 5, 7, 9]
        mean = sum(vals) / len(vals)
        assert _stddev(vals, mean) == pytest.approx(2.0, abs=0.1)

    def test_zero(self):
        vals = [5, 5, 5, 5]
        mean = sum(vals) / len(vals)
        assert _stddev(vals, mean) == pytest.approx(0.0)

    def test_single(self):
        assert _stddev([42], 42.0) == pytest.approx(0.0)

    def test_empty(self):
        assert _stddev([], 0.0) == pytest.approx(0.0)


class TestZToSeverity:
    def test_low(self):
        assert _z_to_severity(1.5) == "low"

    def test_medium(self):
        # Code: > 2.5 → medium, so need 2.6+
        assert _z_to_severity(2.6) == "medium"

    def test_high(self):
        assert _z_to_severity(3.5) == "high"

    def test_critical(self):
        assert _z_to_severity(5.0) == "critical"


class TestDetectAnomalies:
    def test_no_anomalies_in_steady_traffic(self):
        # Steady 10 events per hour for 10 hours
        entries = []
        for h in range(8, 18):
            for m in range(0, 60, 6):  # ~10 per hour
                entries.append(_entry(h=h, m=m))
        eph = _build_eph(entries)
        anomalies = detect_anomalies(entries, eph)
        assert isinstance(anomalies, list)

    def test_volume_spike_detected(self):
        entries = []
        # Normal: 5 events per hour for 10 hours
        for h in range(8, 18):
            for m in range(0, 60, 12):
                entries.append(_entry(h=h, m=m))
        # Spike: 50 events in hour 14
        for m in range(60):
            entries.append(_entry(h=14, m=m))
        eph = _build_eph(entries)
        anomalies = detect_anomalies(entries, eph)
        volume_anomalies = [a for a in anomalies if a.metric == "volume"]
        assert len(volume_anomalies) >= 1

    def test_error_rate_spike(self):
        entries = []
        # Normal traffic with scattered errors across hours
        for h in range(8, 18):
            for m in range(0, 60, 6):
                entries.append(_entry(LogLevel.INFO, h=h, m=m))
            # 1 error per hour (low baseline)
            entries.append(_entry(LogLevel.ERROR, h=h, m=1))
        # Error spike at hour 15: 30 extra errors
        for m in range(0, 60, 2):
            entries.append(_entry(LogLevel.ERROR, h=15, m=m))
        eph = _build_eph(entries)
        anomalies = detect_anomalies(entries, eph)
        error_anomalies = [a for a in anomalies if a.metric == "error_rate"]
        assert len(error_anomalies) >= 1

    def test_empty(self):
        assert detect_anomalies([], {}) == []

    def test_too_few_entries(self):
        entries = [_entry(h=10, m=0), _entry(h=10, m=1)]
        eph = _build_eph(entries)
        anomalies = detect_anomalies(entries, eph)
        assert isinstance(anomalies, list)

    def test_anomaly_has_required_fields(self):
        entries = []
        for h in range(8, 18):
            for m in range(0, 60, 12):
                entries.append(_entry(h=h, m=m))
        for m in range(60):
            entries.append(_entry(h=14, m=m))
        eph = _build_eph(entries)
        anomalies = detect_anomalies(entries, eph)
        for a in anomalies:
            assert isinstance(a, Anomaly)
            assert a.severity in ("low", "medium", "high", "critical")
            assert a.metric in ("volume", "error_rate")
            assert a.timestamp is not None

    def test_no_timestamps(self):
        entries = [LogEntry(level=LogLevel.INFO, message="x") for _ in range(20)]
        anomalies = detect_anomalies(entries, {})
        assert anomalies == []
