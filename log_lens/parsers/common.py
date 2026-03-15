"""Common / generic text log parser.

Handles formats like:
  2024-01-15 10:30:00 ERROR [main] Connection refused
  [2024-01-15T10:30:00.000Z] ERROR: Connection refused
  2024-01-15 10:30:00.123 ERROR main - Connection refused
  ERROR 2024-01-15 10:30:00 Connection refused
"""

from __future__ import annotations

import re
from datetime import datetime

from ..models import LogEntry, LogFormat, LogLevel, normalize_level

# Patterns that match common text log formats
_PATTERNS: list[re.Pattern] = [
    # Pattern 1: timestamp LEVEL [source] message
    # 2024-01-15 10:30:00.123 ERROR [main] Connection refused
    re.compile(
        r'(?P<time>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+'
        r'(?P<level>[A-Z]+)\s+'
        r'(?:\[(?P<source>[^\]]+)\]\s+)?'
        r'(?P<message>.*)'
    ),
    # Pattern 2: [timestamp] LEVEL: message
    # [2024-01-15 10:30:00] ERROR: Connection refused
    re.compile(
        r'\[(?P<time>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\]\s+'
        r'(?P<level>[A-Z]+):\s+'
        r'(?P<message>.*)'
    ),
    # Pattern 3: LEVEL timestamp message
    # ERROR 2024-01-15 10:30:00 Connection refused
    re.compile(
        r'(?P<level>[A-Z]+)\s+'
        r'(?P<time>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+'
        r'(?P<message>.*)'
    ),
    # Pattern 4: timestamp - LEVEL - message (dash-separated)
    # 2024-01-15 10:30:00 - ERROR - Connection refused
    re.compile(
        r'(?P<time>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s*-\s*'
        r'(?P<level>[A-Z]+)\s*-\s*'
        r'(?P<message>.*)'
    ),
    # Pattern 5: timestamp LEVEL source - message
    # 2024-01-15 10:30:00 ERROR main - Connection refused
    re.compile(
        r'(?P<time>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+'
        r'(?P<level>[A-Z]+)\s+'
        r'(?P<source>\S+)\s*-\s*'
        r'(?P<message>.*)'
    ),
]

_TS_FORMATS = (
    "%Y-%m-%dT%H:%M:%S.%fZ",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S.%f%z",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
)


def is_common_log(line: str) -> bool:
    """Check if a line matches any common text log pattern."""
    stripped = line.strip()
    if not stripped:
        return False
    return any(p.match(stripped) for p in _PATTERNS)


def parse_common_line(line: str, source: str = "", line_number: int = 0) -> LogEntry | None:
    """Parse a generic text log line."""
    stripped = line.strip()
    if not stripped:
        return None

    for pattern in _PATTERNS:
        m = pattern.match(stripped)
        if m:
            groups = m.groupdict()

            # Parse timestamp
            ts = _parse_ts(groups.get("time", ""))

            # Parse level
            level_str = groups.get("level", "")
            level = normalize_level(level_str) if level_str else LogLevel.UNKNOWN

            # Message
            message = groups.get("message", "").strip()

            # Source
            src = groups.get("source", "") or source

            return LogEntry(
                timestamp=ts,
                level=level,
                message=message,
                source=src,
                line_number=line_number,
                raw=stripped,
            )

    return None


def _parse_ts(raw: str) -> datetime | None:
    """Try multiple timestamp formats."""
    if not raw:
        return None
    for fmt in _TS_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def detect_common_format() -> LogFormat:
    return LogFormat.COMMON
