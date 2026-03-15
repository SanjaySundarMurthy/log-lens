"""Apache/Nginx access log parser."""

from __future__ import annotations

import re
from datetime import datetime

from ..models import LogEntry, LogFormat, LogLevel

# Apache Combined Log Format:
# 192.168.1.1 - user [10/Oct/2024:13:55:36 -0700] "GET /api/users HTTP/1.1" 200 2326 "http://example.com" "Mozilla/5.0"
#
# Apache Common Log Format:
# 192.168.1.1 - user [10/Oct/2024:13:55:36 -0700] "GET /api/users HTTP/1.1" 200 2326
#
# Nginx with request time:
# 192.168.1.1 - - [10/Oct/2024:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 2326 "-" "Mozilla/5.0" 0.042

_COMBINED_RE = re.compile(
    r'(?P<ip>\S+)\s+'           # client IP
    r'\S+\s+'                   # ident (usually -)
    r'(?P<user>\S+)\s+'         # user (usually -)
    r'\[(?P<time>[^\]]+)\]\s+'  # timestamp
    r'"(?P<method>\w+)\s+'      # request method
    r'(?P<path>\S+)\s+'         # request path
    r'(?P<proto>[^"]+)"\s+'     # protocol
    r'(?P<status>\d{3})\s+'     # status code
    r'(?P<size>\S+)'            # response size
    r'(?:\s+"(?P<referer>[^"]*)"\s+'    # referer (optional)
    r'"(?P<agent>[^"]*)")?'             # user-agent (optional)
    r'(?:\s+(?P<duration>[\d.]+))?'     # request duration in seconds (optional, nginx)
)

_TS_FORMAT = "%d/%b/%Y:%H:%M:%S %z"


def is_apache_log(line: str) -> bool:
    """Check if a line matches Apache/Nginx access log format."""
    return bool(_COMBINED_RE.match(line.strip()))


def parse_apache_line(line: str, source: str = "", line_number: int = 0) -> LogEntry | None:
    """Parse a single Apache/Nginx access log line."""
    m = _COMBINED_RE.match(line.strip())
    if not m:
        return None

    # Parse timestamp
    ts = None
    try:
        ts = datetime.strptime(m.group("time"), _TS_FORMAT)
    except ValueError:
        pass

    # Parse status code
    status = int(m.group("status"))

    # Determine level from status code
    level = _status_to_level(status)

    # Parse response size
    size_str = m.group("size")
    size = int(size_str) if size_str != "-" else 0

    # Parse duration (nginx)
    duration_ms = None
    if m.group("duration"):
        try:
            duration_ms = float(m.group("duration")) * 1000  # convert to ms
        except ValueError:
            pass

    method = m.group("method")
    path = m.group("path")
    message = f'{method} {path} → {status}'

    fields: dict = {
        "ip": m.group("ip"),
        "method": method,
        "path": path,
        "status": status,
        "size": size,
        "protocol": m.group("proto"),
    }

    if m.group("user") and m.group("user") != "-":
        fields["user"] = m.group("user")
    if m.group("referer") and m.group("referer") != "-":
        fields["referer"] = m.group("referer")
    if m.group("agent"):
        fields["user_agent"] = m.group("agent")
    if duration_ms is not None:
        fields["duration_ms"] = duration_ms

    return LogEntry(
        timestamp=ts,
        level=level,
        message=message,
        source=source,
        line_number=line_number,
        raw=line.strip(),
        fields=fields,
    )


def _status_to_level(status: int) -> LogLevel:
    """Map HTTP status code to log level."""
    if status < 300:
        return LogLevel.INFO
    if status < 400:
        return LogLevel.INFO
    if status < 500:
        return LogLevel.WARN
    return LogLevel.ERROR


def detect_apache_format() -> LogFormat:
    return LogFormat.APACHE
