"""HTTP-specific log analysis — status codes, latency, endpoints."""

from __future__ import annotations

from ..models import HttpStats, LogEntry


def analyze_http(entries: list[LogEntry]) -> HttpStats:
    """Analyze HTTP-related log entries (typically from access logs)."""
    stats = HttpStats()

    for entry in entries:
        status = entry.fields.get("status")
        if status is None:
            continue

        stats.total_requests += 1

        # Status codes
        status_int = int(status)
        stats.status_codes[status_int] = stats.status_codes.get(status_int, 0) + 1

        # Methods
        method = entry.fields.get("method", "UNKNOWN")
        stats.methods[method] = stats.methods.get(method, 0) + 1

        # Endpoints
        path = entry.fields.get("path", "")
        if path:
            # Normalize path: remove query params and collapse IDs
            normalized = _normalize_path(path)
            stats.endpoints[normalized] = stats.endpoints.get(normalized, 0) + 1

        # Latency
        duration_ms = entry.fields.get("duration_ms")
        if duration_ms is not None:
            try:
                stats.latencies_ms.append(float(duration_ms))
            except (ValueError, TypeError):
                pass

    return stats


def _normalize_path(path: str) -> str:
    """Normalize URL path for grouping.

    Replaces numeric IDs and UUIDs with placeholders.
    /api/users/123/orders/456 → /api/users/:id/orders/:id
    """
    import re

    # Remove query string
    path = path.split("?")[0]

    # Replace UUIDs
    path = re.sub(
        r'/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',
        '/:uuid',
        path,
    )

    # Replace numeric path segments
    path = re.sub(r'/\d+', '/:id', path)

    return path
