"""JSON log parser — handles structured JSON log lines."""

from __future__ import annotations

import json
from datetime import datetime

from ..models import LogEntry, LogFormat, normalize_level

# Common timestamp field names (priority order)
_TS_FIELDS = ("timestamp", "time", "ts", "@timestamp", "datetime", "date", "created", "logged_at", "event_time")

# Common level field names
_LEVEL_FIELDS = ("level", "severity", "loglevel", "log_level", "lvl", "priority")

# Common message field names
_MSG_FIELDS = ("message", "msg", "text", "log", "body", "description", "error", "detail")

# Common source/service fields
_SRC_FIELDS = ("service", "source", "logger", "component", "module", "app", "application", "name")

# Common timestamp formats to try
_TS_FORMATS = (
    "%Y-%m-%dT%H:%M:%S.%fZ",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S.%f%z",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%d/%b/%Y:%H:%M:%S %z",
    "%b %d %H:%M:%S",
)


def is_json_log(line: str) -> bool:
    """Check if a line looks like a JSON log entry."""
    stripped = line.strip()
    return stripped.startswith("{") and stripped.endswith("}")


def parse_json_line(line: str, source: str = "", line_number: int = 0) -> LogEntry | None:
    """Parse a single JSON log line."""
    try:
        data = json.loads(line.strip())
    except (json.JSONDecodeError, ValueError):
        return None

    if not isinstance(data, dict):
        return None

    # Extract timestamp
    ts = _extract_timestamp(data)

    # Extract level
    level_str = _extract_field(data, _LEVEL_FIELDS) or ""
    level = normalize_level(level_str)

    # Extract message
    message = _extract_field(data, _MSG_FIELDS) or ""
    if not message:
        # Fall back: concatenate remaining interesting fields
        skip = set(_TS_FIELDS) | set(_LEVEL_FIELDS) | set(_SRC_FIELDS)
        parts = [f"{k}={v}" for k, v in data.items() if k.lower() not in skip and isinstance(v, (str, int, float))]
        message = " ".join(parts[:5])

    # Extract source
    src = _extract_field(data, _SRC_FIELDS) or source

    # Collect remaining fields as extras
    used_keys = set()
    for group in (_TS_FIELDS, _LEVEL_FIELDS, _MSG_FIELDS, _SRC_FIELDS):
        for f in group:
            for k in data:
                if k.lower() == f:
                    used_keys.add(k)
    extras = {k: v for k, v in data.items() if k not in used_keys}

    return LogEntry(
        timestamp=ts,
        level=level,
        message=str(message),
        source=src,
        line_number=line_number,
        raw=line.strip(),
        fields=extras,
    )


def _extract_field(data: dict, field_names: tuple[str, ...]) -> str | None:
    """Extract value by trying multiple field names (case-insensitive)."""
    data_lower = {k.lower(): v for k, v in data.items()}
    for name in field_names:
        if name in data_lower:
            return str(data_lower[name])
    return None


def _extract_timestamp(data: dict) -> datetime | None:
    """Extract and parse timestamp from JSON data."""
    raw = _extract_field(data, _TS_FIELDS)
    if not raw:
        return None

    # Try numeric epoch (seconds or milliseconds)
    try:
        num = float(raw)
        if num > 1e12:  # milliseconds
            return datetime.fromtimestamp(num / 1000)
        if num > 1e9:  # seconds
            return datetime.fromtimestamp(num)
    except (ValueError, OSError):
        pass

    # Try string formats
    return _parse_timestamp_str(raw)


def _parse_timestamp_str(raw: str) -> datetime | None:
    """Try multiple timestamp formats."""
    for fmt in _TS_FORMATS:
        try:
            dt = datetime.strptime(raw, fmt)
            # Fix year for syslog-style (no year)
            if dt.year == 1900:
                dt = dt.replace(year=datetime.now().year)
            return dt
        except ValueError:
            continue
    return None


def detect_json_format() -> LogFormat:
    return LogFormat.JSON
