"""Data models for log-lens."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class LogLevel(str, Enum):
    """Standardized log levels."""

    TRACE = "TRACE"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    FATAL = "FATAL"
    UNKNOWN = "UNKNOWN"


# Severity ordering (higher = worse)
LEVEL_SEVERITY: dict[LogLevel, int] = {
    LogLevel.TRACE: 0,
    LogLevel.DEBUG: 1,
    LogLevel.INFO: 2,
    LogLevel.WARN: 3,
    LogLevel.ERROR: 4,
    LogLevel.FATAL: 5,
    LogLevel.UNKNOWN: -1,
}

# Display colors for Rich
LEVEL_COLORS: dict[LogLevel, str] = {
    LogLevel.TRACE: "dim",
    LogLevel.DEBUG: "cyan",
    LogLevel.INFO: "green",
    LogLevel.WARN: "yellow",
    LogLevel.ERROR: "red",
    LogLevel.FATAL: "bold red",
    LogLevel.UNKNOWN: "dim",
}

# Emoji icons
LEVEL_ICONS: dict[LogLevel, str] = {
    LogLevel.TRACE: "🔍",
    LogLevel.DEBUG: "🐛",
    LogLevel.INFO: "ℹ️",
    LogLevel.WARN: "⚠️",
    LogLevel.ERROR: "❌",
    LogLevel.FATAL: "💀",
    LogLevel.UNKNOWN: "❓",
}


class LogFormat(str, Enum):
    """Detected log file format."""

    JSON = "JSON"
    APACHE = "Apache/Nginx"
    SYSLOG = "Syslog"
    COMMON = "Common Text"
    UNKNOWN = "Unknown"


# Mapping for level string normalization
_LEVEL_ALIASES: dict[str, LogLevel] = {
    "trace": LogLevel.TRACE,
    "debug": LogLevel.DEBUG,
    "info": LogLevel.INFO,
    "information": LogLevel.INFO,
    "notice": LogLevel.INFO,
    "warn": LogLevel.WARN,
    "warning": LogLevel.WARN,
    "error": LogLevel.ERROR,
    "err": LogLevel.ERROR,
    "critical": LogLevel.FATAL,
    "fatal": LogLevel.FATAL,
    "crit": LogLevel.FATAL,
    "emerg": LogLevel.FATAL,
    "emergency": LogLevel.FATAL,
    "alert": LogLevel.FATAL,
    "panic": LogLevel.FATAL,
}


def normalize_level(raw: str) -> LogLevel:
    """Normalize any log level string to LogLevel enum."""
    return _LEVEL_ALIASES.get(raw.strip().lower(), LogLevel.UNKNOWN)


@dataclass
class LogEntry:
    """A single parsed log line."""

    timestamp: datetime | None = None
    level: LogLevel = LogLevel.UNKNOWN
    message: str = ""
    source: str = ""  # filename or service name
    line_number: int = 0
    raw: str = ""
    fields: dict = field(default_factory=dict)  # extra structured data

    @property
    def is_error(self) -> bool:
        return self.level in (LogLevel.ERROR, LogLevel.FATAL)

    @property
    def severity(self) -> int:
        return LEVEL_SEVERITY.get(self.level, -1)


@dataclass
class ErrorCluster:
    """A group of similar error messages."""

    pattern: str  # normalized pattern
    count: int = 0
    level: LogLevel = LogLevel.ERROR
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    samples: list[str] = field(default_factory=list)  # raw message samples (max 3)

    @property
    def duration(self) -> timedelta | None:
        if self.first_seen and self.last_seen:
            return self.last_seen - self.first_seen
        return None


@dataclass
class HttpStats:
    """HTTP-specific analysis results."""

    total_requests: int = 0
    status_codes: dict[int, int] = field(default_factory=dict)
    methods: dict[str, int] = field(default_factory=dict)
    endpoints: dict[str, int] = field(default_factory=dict)
    latencies_ms: list[float] = field(default_factory=list)

    @property
    def avg_latency(self) -> float:
        return sum(self.latencies_ms) / len(self.latencies_ms) if self.latencies_ms else 0.0

    @property
    def p50_latency(self) -> float:
        return self._percentile(50)

    @property
    def p95_latency(self) -> float:
        return self._percentile(95)

    @property
    def p99_latency(self) -> float:
        return self._percentile(99)

    @property
    def success_count(self) -> int:
        return sum(v for k, v in self.status_codes.items() if 200 <= k < 400)

    @property
    def client_error_count(self) -> int:
        return sum(v for k, v in self.status_codes.items() if 400 <= k < 500)

    @property
    def server_error_count(self) -> int:
        return sum(v for k, v in self.status_codes.items() if k >= 500)

    @property
    def success_rate(self) -> float:
        return (self.success_count / self.total_requests * 100) if self.total_requests else 0.0

    @property
    def error_rate(self) -> float:
        return (self.server_error_count / self.total_requests * 100) if self.total_requests else 0.0

    @property
    def top_endpoints(self) -> list[tuple[str, int]]:
        return sorted(self.endpoints.items(), key=lambda x: x[1], reverse=True)[:15]

    @property
    def slowest_endpoints(self) -> list[tuple[str, float]]:
        """This requires per-endpoint latency tracking — simplified as top by count."""
        return self.top_endpoints

    def _percentile(self, p: int) -> float:
        if not self.latencies_ms:
            return 0.0
        s = sorted(self.latencies_ms)
        k = (len(s) - 1) * (p / 100)
        f = int(math.floor(k))
        c = int(math.ceil(k))
        if f == c:
            return s[f]
        return s[f] * (c - k) + s[c] * (k - f)


@dataclass
class Anomaly:
    """A detected anomaly / spike in the logs."""

    timestamp: str  # time window key
    description: str
    severity: str  # "low", "medium", "high", "critical"
    metric: str  # "error_rate", "volume", "latency"
    value: float
    baseline: float

    @property
    def deviation(self) -> float:
        return self.value / self.baseline if self.baseline > 0 else 0.0


@dataclass
class LogAnalysis:
    """Complete log analysis result."""

    total_lines: int = 0
    parsed_lines: int = 0
    failed_lines: int = 0
    format_detected: LogFormat = LogFormat.UNKNOWN
    time_start: datetime | None = None
    time_end: datetime | None = None

    # Level distribution
    level_counts: dict[str, int] = field(default_factory=dict)

    # Timeline (events per hour)
    events_per_hour: dict[str, int] = field(default_factory=dict)

    # Error analysis
    error_clusters: list[ErrorCluster] = field(default_factory=list)

    # HTTP stats (None if not HTTP logs)
    http_stats: HttpStats | None = None

    # Anomalies
    anomalies: list[Anomaly] = field(default_factory=list)

    # Source files
    source_files: list[str] = field(default_factory=list)

    @property
    def duration(self) -> timedelta | None:
        if self.time_start and self.time_end:
            return self.time_end - self.time_start
        return None

    @property
    def duration_str(self) -> str:
        d = self.duration
        if not d:
            return "N/A"
        secs = int(d.total_seconds())
        if secs < 60:
            return f"{secs}s"
        if secs < 3600:
            return f"{secs // 60}m {secs % 60}s"
        hrs = secs // 3600
        mins = (secs % 3600) // 60
        return f"{hrs}h {mins}m"

    @property
    def error_count(self) -> int:
        return self.level_counts.get(LogLevel.ERROR.value, 0) + self.level_counts.get(LogLevel.FATAL.value, 0)

    @property
    def warn_count(self) -> int:
        return self.level_counts.get(LogLevel.WARN.value, 0)

    @property
    def error_rate(self) -> float:
        return (self.error_count / self.parsed_lines * 100) if self.parsed_lines else 0.0

    @property
    def parse_rate(self) -> float:
        return (self.parsed_lines / self.total_lines * 100) if self.total_lines else 0.0

    @property
    def events_per_second(self) -> float:
        d = self.duration
        if not d or d.total_seconds() == 0:
            return 0.0
        return self.parsed_lines / d.total_seconds()

    @property
    def health_score(self) -> int:
        """Calculate health score 0-100 based on log quality."""
        score = 100

        # Error rate penalty
        er = self.error_rate
        if er > 25:
            score -= 55
        elif er > 10:
            score -= 40
        elif er > 5:
            score -= 25
        elif er > 1:
            score -= 10

        # Fatal count penalty
        fatals = self.level_counts.get(LogLevel.FATAL.value, 0)
        if fatals > 5:
            score -= 20
        elif fatals > 0:
            score -= 10

        # Anomaly penalty
        high_anomalies = sum(1 for a in self.anomalies if a.severity in ("high", "critical"))
        if high_anomalies > 3:
            score -= 15
        elif high_anomalies > 0:
            score -= 5

        # HTTP 5xx penalty
        if self.http_stats:
            http_err = self.http_stats.error_rate
            if http_err > 5:
                score -= 15
            elif http_err > 1:
                score -= 8

        # Parse failure penalty
        fail_rate = (self.failed_lines / self.total_lines * 100) if self.total_lines else 0
        if fail_rate > 20:
            score -= 10
        elif fail_rate > 5:
            score -= 5

        return max(0, min(100, score))

    @property
    def health_grade(self) -> str:
        s = self.health_score
        if s >= 95:
            return "A+"
        if s >= 90:
            return "A"
        if s >= 80:
            return "B"
        if s >= 70:
            return "C"
        if s >= 60:
            return "D"
        return "F"

    @property
    def grade_color(self) -> str:
        g = self.health_grade
        if g.startswith("A"):
            return "green"
        if g == "B":
            return "blue"
        if g == "C":
            return "yellow"
        if g == "D":
            return "orange1"
        return "red"
