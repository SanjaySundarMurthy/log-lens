"""Syslog format parser."""

from __future__ import annotations

import re
from datetime import datetime

from ..models import LogEntry, LogFormat, LogLevel, normalize_level

# Syslog format examples:
# Jan 15 10:30:00 hostname app[1234]: ERROR Connection refused to database
# 2024-01-15T10:30:00.000Z hostname app[1234]: ERROR Connection refused
# <134>Jan 15 10:30:00 hostname app: message

_SYSLOG_RE = re.compile(
    r'(?:<\d+>)?'                          # optional priority
    r'(?P<time>'
    r'(?:[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})'  # BSD: Jan 15 10:30:00
    r'|(?:\d{4}-\d{2}-\d{2}T\S+)'                         # ISO: 2024-01-15T10:30:00
    r')\s+'
    r'(?P<host>\S+)\s+'                     # hostname
    r'(?P<app>[^\[:]+)'                     # application name
    r'(?:\[(?P<pid>\d+)\])?'               # optional PID
    r':\s*'
    r'(?:(?P<level>[A-Z]+)\s+)?'           # optional level
    r'(?P<message>.*)',                     # message
    re.IGNORECASE,
)

_BSD_TS = "%b %d %H:%M:%S"


def is_syslog(line: str) -> bool:
    """Check if a line looks like syslog."""
    stripped = line.strip()
    # Quick checks before regex
    if stripped.startswith("<") and ">" in stripped[:6]:
        return True
    return bool(_SYSLOG_RE.match(stripped))


def parse_syslog_line(line: str, source: str = "", line_number: int = 0) -> LogEntry | None:
    """Parse a single syslog line."""
    m = _SYSLOG_RE.match(line.strip())
    if not m:
        return None

    # Parse timestamp
    ts = None
    raw_time = m.group("time")
    if raw_time:
        try:
            ts = datetime.strptime(raw_time, _BSD_TS)
            if ts.year == 1900:
                ts = ts.replace(year=datetime.now().year)
        except ValueError:
            # Try ISO format
            for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
                try:
                    ts = datetime.strptime(raw_time, fmt)
                    break
                except ValueError:
                    continue

    # Extract level
    level_str = m.group("level") or ""
    level = normalize_level(level_str) if level_str else _infer_level_from_message(m.group("message"))

    # Build fields
    fields: dict = {"hostname": m.group("host"), "app": m.group("app").strip()}
    if m.group("pid"):
        fields["pid"] = int(m.group("pid"))

    return LogEntry(
        timestamp=ts,
        level=level,
        message=m.group("message").strip(),
        source=source or m.group("app").strip(),
        line_number=line_number,
        raw=line.strip(),
        fields=fields,
    )


def _infer_level_from_message(msg: str) -> LogLevel:
    """Try to infer level from message content."""
    upper = msg.upper()
    if "FATAL" in upper or "PANIC" in upper or "EMERG" in upper:
        return LogLevel.FATAL
    if "ERROR" in upper or "FAIL" in upper or "EXCEPTION" in upper:
        return LogLevel.ERROR
    if "WARN" in upper:
        return LogLevel.WARN
    if "DEBUG" in upper:
        return LogLevel.DEBUG
    return LogLevel.INFO


def detect_syslog_format() -> LogFormat:
    return LogFormat.SYSLOG
