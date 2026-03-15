"""Tests for log_lens.analyzers.http — HTTP log analysis."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from log_lens.analyzers.http import _normalize_path, analyze_http
from log_lens.models import LogEntry, LogLevel


def _ts(m: int = 0) -> datetime:
    return datetime(2024, 6, 15, 10, m, 0, tzinfo=timezone.utc)


def _http_entry(status: int = 200, method: str = "GET", path: str = "/api/users",
                latency: float = 50.0, m: int = 0) -> LogEntry:
    return LogEntry(
        timestamp=_ts(m),
        level=LogLevel.INFO,
        message=f"{method} {path} {status}",
        raw=f"{method} {path} {status}",
        fields={
            "status": status,
            "method": method,
            "path": path,
            "duration_ms": latency,
        },
    )


class TestNormalizePath:
    def test_numeric_id(self):
        assert _normalize_path("/api/users/123") == "/api/users/:id"

    def test_uuid_id(self):
        result = _normalize_path("/api/users/550e8400-e29b-41d4-a716-446655440000")
        assert ":uuid" in result

    def test_no_id(self):
        assert _normalize_path("/api/users") == "/api/users"

    def test_multiple_ids(self):
        result = _normalize_path("/api/users/123/posts/456")
        assert result == "/api/users/:id/posts/:id"

    def test_empty(self):
        assert _normalize_path("") == ""

    def test_root(self):
        assert _normalize_path("/") == "/"


class TestAnalyzeHttp:
    def test_basic_stats(self):
        entries = [
            _http_entry(200, "GET", "/api/users", 50.0, 0),
            _http_entry(201, "POST", "/api/users", 100.0, 1),
            _http_entry(404, "GET", "/api/missing", 10.0, 2),
            _http_entry(500, "GET", "/api/error", 200.0, 3),
        ]
        stats = analyze_http(entries)
        assert stats is not None
        assert stats.total_requests == 4
        assert stats.status_codes[200] == 1
        assert stats.status_codes[500] == 1

    def test_methods(self):
        entries = [
            _http_entry(200, "GET", "/", 10, 0),
            _http_entry(200, "GET", "/", 10, 1),
            _http_entry(201, "POST", "/", 20, 2),
        ]
        stats = analyze_http(entries)
        assert stats.methods["GET"] == 2
        assert stats.methods["POST"] == 1

    def test_latency_percentiles(self):
        entries = [_http_entry(200, latency=float(i)) for i in range(1, 101)]
        stats = analyze_http(entries)
        assert stats.avg_latency > 0
        assert stats.p50_latency > 0
        assert stats.p95_latency > stats.p50_latency
        assert stats.p99_latency >= stats.p95_latency

    def test_success_rate(self):
        entries = [
            _http_entry(200), _http_entry(200), _http_entry(200), _http_entry(200),
            _http_entry(500),
        ]
        stats = analyze_http(entries)
        assert stats.success_rate == pytest.approx(80.0)  # percentage
        assert stats.error_rate == pytest.approx(20.0)  # percentage

    def test_top_endpoints(self):
        entries = [
            _http_entry(200, path="/api/users", m=0),
            _http_entry(200, path="/api/users", m=1),
            _http_entry(200, path="/api/users", m=2),
            _http_entry(200, path="/api/health", m=3),
        ]
        stats = analyze_http(entries)
        assert len(stats.top_endpoints) > 0
        assert stats.top_endpoints[0][0] == "/api/users"

    def test_no_http_data(self):
        entries = [LogEntry(level=LogLevel.INFO, message="no http")]
        stats = analyze_http(entries)
        assert stats is None or stats.total_requests == 0

    def test_empty(self):
        stats = analyze_http([])
        assert stats is None or stats.total_requests == 0

    def test_endpoint_normalization(self):
        entries = [
            _http_entry(200, path="/api/users/1", m=0),
            _http_entry(200, path="/api/users/2", m=1),
            _http_entry(200, path="/api/users/3", m=2),
        ]
        stats = analyze_http(entries)
        if stats and stats.top_endpoints:
            # All three should be grouped under /api/users/:id
            assert stats.top_endpoints[0][1] == 3
