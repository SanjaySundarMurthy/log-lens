"""Auto-detect log format and parse log files."""

from __future__ import annotations

from pathlib import Path

from ..models import LogEntry, LogFormat
from .apache import is_apache_log, parse_apache_line
from .common import is_common_log, parse_common_line
from .json_parser import is_json_log, parse_json_line
from .syslog_parser import is_syslog, parse_syslog_line

# Detection order matters — most specific first
_DETECTORS: list[tuple[LogFormat, callable, callable]] = [
    (LogFormat.JSON, is_json_log, parse_json_line),
    (LogFormat.APACHE, is_apache_log, parse_apache_line),
    (LogFormat.SYSLOG, is_syslog, parse_syslog_line),
    (LogFormat.COMMON, is_common_log, parse_common_line),
]


def detect_format(lines: list[str], sample_size: int = 20) -> LogFormat:
    """Detect the log format by sampling lines.

    Checks up to `sample_size` non-empty lines and uses a vote.
    """
    if not lines:
        return LogFormat.UNKNOWN

    votes: dict[LogFormat, int] = {}
    checked = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if checked >= sample_size:
            break
        checked += 1

        for fmt, detector, _ in _DETECTORS:
            if detector(stripped):
                votes[fmt] = votes.get(fmt, 0) + 1
                break

    if not votes:
        return LogFormat.UNKNOWN

    # Return format with most votes
    return max(votes, key=lambda f: votes[f])


def _get_parser(fmt: LogFormat):
    """Get the parser function for a format."""
    for f, _, parser in _DETECTORS:
        if f == fmt:
            return parser
    return None


def parse_file(
    filepath: str,
    fmt: LogFormat | None = None,
) -> tuple[list[LogEntry], LogFormat, int, int]:
    """Parse a log file, auto-detecting format if not specified.

    Returns:
        (entries, detected_format, total_lines, failed_lines)
    """
    p = Path(filepath)
    if not p.is_file():
        return [], LogFormat.UNKNOWN, 0, 0

    try:
        raw_lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return [], LogFormat.UNKNOWN, 0, 0

    if not raw_lines:
        return [], LogFormat.UNKNOWN, 0, 0

    # Detect format
    detected = fmt or detect_format(raw_lines)
    parser = _get_parser(detected)

    if parser is None:
        return [], detected, len(raw_lines), len(raw_lines)

    entries: list[LogEntry] = []
    total = 0
    failed = 0
    source = p.name

    for i, line in enumerate(raw_lines, 1):
        stripped = line.strip()
        if not stripped:
            continue
        total += 1

        entry = parser(stripped, source=source, line_number=i)
        if entry:
            entries.append(entry)
        else:
            failed += 1

    return entries, detected, total, failed


def parse_files(
    paths: list[str],
    fmt: LogFormat | None = None,
) -> tuple[list[LogEntry], LogFormat, int, int, list[str]]:
    """Parse multiple log files.

    Returns:
        (entries, detected_format, total_lines, failed_lines, source_files)
    """
    all_entries: list[LogEntry] = []
    total_lines = 0
    failed_lines = 0
    detected_format = LogFormat.UNKNOWN
    source_files: list[str] = []

    for path in paths:
        entries, det, total, failed = parse_file(path, fmt)
        all_entries.extend(entries)
        total_lines += total
        failed_lines += failed
        source_files.append(path)
        if detected_format == LogFormat.UNKNOWN and det != LogFormat.UNKNOWN:
            detected_format = det

    # Sort by timestamp if available
    all_entries.sort(key=lambda e: e.timestamp or e.timestamp.__class__.min if e.timestamp else 0, reverse=False)

    return all_entries, detected_format, total_lines, failed_lines, source_files


def collect_log_files(path: str) -> list[str]:
    """Collect log files from a path (file or directory)."""
    p = Path(path)

    if p.is_file():
        return [str(p)]

    if p.is_dir():
        files = []
        extensions = (".log", ".txt", ".json", ".jsonl", ".out", ".err")
        for ext in extensions:
            files.extend(str(f) for f in sorted(p.glob(f"*{ext}")))
        # Also check files with no extension that look like logs
        for f in sorted(p.iterdir()):
            if f.is_file() and f.suffix == "" and f.name not in ("LICENSE", "README", "Makefile"):
                files.append(str(f))
        return files

    return []
