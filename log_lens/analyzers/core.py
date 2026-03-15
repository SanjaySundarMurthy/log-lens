"""Core analyzer — orchestrates all analysis on parsed log entries."""

from __future__ import annotations

from ..models import LogAnalysis, LogEntry, LogFormat
from .anomaly import detect_anomalies
from .errors import cluster_errors
from .http import analyze_http


def analyze(
    entries: list[LogEntry],
    format_detected: LogFormat = LogFormat.UNKNOWN,
    total_lines: int = 0,
    failed_lines: int = 0,
    source_files: list[str] | None = None,
) -> LogAnalysis:
    """Run full analysis on parsed log entries."""
    analysis = LogAnalysis(
        total_lines=total_lines or len(entries),
        parsed_lines=len(entries),
        failed_lines=failed_lines,
        format_detected=format_detected,
        source_files=source_files or [],
    )

    if not entries:
        return analysis

    # Time range
    timestamped = [e for e in entries if e.timestamp]
    if timestamped:
        analysis.time_start = min(e.timestamp for e in timestamped)
        analysis.time_end = max(e.timestamp for e in timestamped)

    # Level distribution
    analysis.level_counts = _count_levels(entries)

    # Timeline (events per hour)
    analysis.events_per_hour = _events_per_hour(entries)

    # Error clustering
    error_entries = [e for e in entries if e.is_error]
    analysis.error_clusters = cluster_errors(error_entries)

    # HTTP analysis (if access log data is present)
    http_entries = [e for e in entries if e.fields.get("status")]
    if http_entries:
        analysis.http_stats = analyze_http(http_entries)

    # Anomaly detection
    analysis.anomalies = detect_anomalies(entries, analysis.events_per_hour)

    return analysis


def _count_levels(entries: list[LogEntry]) -> dict[str, int]:
    """Count entries per log level."""
    counts: dict[str, int] = {}
    for e in entries:
        key = e.level.value
        counts[key] = counts.get(key, 0) + 1
    return counts


def _events_per_hour(entries: list[LogEntry]) -> dict[str, int]:
    """Group entries by hour."""
    hours: dict[str, int] = {}
    for e in entries:
        if e.timestamp:
            key = e.timestamp.strftime("%Y-%m-%d %H:00")
            hours[key] = hours.get(key, 0) + 1
    return dict(sorted(hours.items()))
