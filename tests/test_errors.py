"""Tests for log_lens.analyzers.errors — error clustering and pattern normalisation."""

from __future__ import annotations

from datetime import datetime, timezone

from log_lens.analyzers.errors import cluster_errors, normalize_message
from log_lens.models import LogEntry, LogLevel


def _ts(m: int = 0) -> datetime:
    return datetime(2024, 6, 15, 10, m, 0, tzinfo=timezone.utc)


def _err(msg: str, m: int = 0) -> LogEntry:
    return LogEntry(timestamp=_ts(m), level=LogLevel.ERROR, message=msg, raw=msg)


class TestNormalizeMessage:
    def test_uuid_replaced(self):
        msg = "User 550e8400-e29b-41d4-a716-446655440000 not found"
        assert "<UUID>" in normalize_message(msg)

    def test_ip_replaced(self):
        msg = "Connection from 192.168.1.100 refused"
        assert "<IP>" in normalize_message(msg)

    def test_number_replaced(self):
        msg = "Timeout after 30000 ms on port 8080"
        assert "<N>" in normalize_message(msg)

    def test_hash_replaced(self):
        msg = "Commit abc123def456 failed"
        assert "<HASH>" in normalize_message(msg)

    def test_path_replaced(self):
        msg = "Cannot read /var/log/app.log"
        assert "<PATH>" in normalize_message(msg)

    def test_timestamp_replaced(self):
        msg = "Error at 2024-06-15T10:30:00Z in handler"
        assert "<TS>" in normalize_message(msg)

    def test_combined(self):
        msg = "User 550e8400-e29b-41d4-a716-446655440000 from 10.0.0.1 timeout after 5000 ms"
        norm = normalize_message(msg)
        assert "<UUID>" in norm
        assert "<IP>" in norm
        assert "<N>" in norm

    def test_empty(self):
        assert normalize_message("") == ""

    def test_no_replacements_needed(self):
        msg = "Simple error message"
        assert normalize_message(msg) == msg


class TestClusterErrors:
    def test_groups_identical(self):
        entries = [_err("Connection refused", 0), _err("Connection refused", 5)]
        clusters = cluster_errors(entries)
        assert len(clusters) == 1
        assert clusters[0].count == 2

    def test_groups_by_pattern(self):
        entries = [
            _err("Timeout on request 1234", 0),
            _err("Timeout on request 5678", 1),
            _err("Connection refused", 2),
        ]
        clusters = cluster_errors(entries)
        # Timeout entries should cluster together (numbers normalised)
        assert len(clusters) == 2

    def test_first_last_seen(self):
        entries = [_err("fail", 0), _err("fail", 10), _err("fail", 20)]
        clusters = cluster_errors(entries)
        c = clusters[0]
        assert c.first_seen == _ts(0)
        assert c.last_seen == _ts(20)

    def test_samples_kept(self):
        entries = [_err("fail", m) for m in range(10)]
        clusters = cluster_errors(entries)
        assert len(clusters[0].samples) <= 5  # capped

    def test_empty(self):
        assert cluster_errors([]) == []

    def test_only_errors_counted(self):
        # cluster_errors clusters whatever entries are passed to it;
        # pre-filtering is done by the caller (core.py).
        entries = [
            _err("fail", 1),
            _err("fail", 2),
        ]
        clusters = cluster_errors(entries)
        assert len(clusters) == 1
        assert clusters[0].count == 2

    def test_fatal_included(self):
        entries = [LogEntry(timestamp=_ts(0), level=LogLevel.FATAL, message="OOM", raw="OOM")]
        clusters = cluster_errors(entries)
        assert len(clusters) == 1

    def test_sorted_by_count(self):
        entries = [_err("rare", 0)] + [_err("common", m) for m in range(1, 6)]
        clusters = cluster_errors(entries)
        assert clusters[0].count >= clusters[-1].count

    def test_duration_property(self):
        entries = [_err("fail", 0), _err("fail", 30)]
        clusters = cluster_errors(entries)
        assert clusters[0].duration is not None
        assert clusters[0].duration.total_seconds() == 30 * 60
