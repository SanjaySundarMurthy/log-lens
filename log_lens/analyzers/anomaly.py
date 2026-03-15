"""Anomaly / spike detection in log data."""

from __future__ import annotations

import math

from ..models import Anomaly, LogEntry


def detect_anomalies(
    entries: list[LogEntry],
    events_per_hour: dict[str, int],
    z_threshold: float = 2.0,
) -> list[Anomaly]:
    """Detect anomalies in log data using statistical analysis.

    Looks for:
    1. Volume spikes — hours with unusually high event count
    2. Error rate spikes — hours with unusually high error ratio
    """
    anomalies: list[Anomaly] = []

    if len(events_per_hour) < 3:
        return anomalies

    # --- Volume spike detection ---
    volumes = list(events_per_hour.values())
    mean_vol = sum(volumes) / len(volumes)
    std_vol = _stddev(volumes, mean_vol)

    if std_vol > 0:
        for hour, count in events_per_hour.items():
            z_score = (count - mean_vol) / std_vol
            if z_score > z_threshold:
                severity = _z_to_severity(z_score)
                anomalies.append(Anomaly(
                    timestamp=hour,
                    description=f"Volume spike: {count} events (avg {mean_vol:.0f})",
                    severity=severity,
                    metric="volume",
                    value=float(count),
                    baseline=mean_vol,
                ))

    # --- Error rate spike detection ---
    error_per_hour = _error_counts_per_hour(entries)
    if error_per_hour and len(error_per_hour) >= 3:
        error_rates: dict[str, float] = {}
        for hour in events_per_hour:
            total = events_per_hour[hour]
            errors = error_per_hour.get(hour, 0)
            if total > 0:
                error_rates[hour] = errors / total * 100

        if error_rates:
            rates = list(error_rates.values())
            mean_rate = sum(rates) / len(rates)
            std_rate = _stddev(rates, mean_rate)

            if std_rate > 0:
                for hour, rate in error_rates.items():
                    z_score = (rate - mean_rate) / std_rate
                    if z_score > z_threshold and rate > 1.0:  # at least 1% error rate
                        severity = _z_to_severity(z_score)
                        anomalies.append(Anomaly(
                            timestamp=hour,
                            description=f"Error rate spike: {rate:.1f}% (avg {mean_rate:.1f}%)",
                            severity=severity,
                            metric="error_rate",
                            value=rate,
                            baseline=mean_rate,
                        ))

    # Sort by severity (critical first)
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    anomalies.sort(key=lambda a: severity_order.get(a.severity, 4))

    return anomalies


def _error_counts_per_hour(entries: list[LogEntry]) -> dict[str, int]:
    """Count error entries per hour."""
    counts: dict[str, int] = {}
    for e in entries:
        if e.timestamp and e.is_error:
            key = e.timestamp.strftime("%Y-%m-%d %H:00")
            counts[key] = counts.get(key, 0) + 1
    return counts


def _stddev(values: list[float | int], mean: float) -> float:
    """Calculate standard deviation."""
    if len(values) < 2:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(variance)


def _z_to_severity(z: float) -> str:
    """Map z-score to severity level."""
    if z > 4.0:
        return "critical"
    if z > 3.0:
        return "high"
    if z > 2.5:
        return "medium"
    return "low"
