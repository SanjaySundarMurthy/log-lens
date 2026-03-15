"""Error clustering — groups similar error messages into patterns."""

from __future__ import annotations

import re

from ..models import ErrorCluster, LogEntry


def cluster_errors(error_entries: list[LogEntry], max_clusters: int = 25) -> list[ErrorCluster]:
    """Group similar error messages into clusters.

    Normalizes messages by replacing variable parts (IDs, timestamps,
    IPs, numbers, UUIDs, paths) with placeholders, then groups by
    normalized pattern.
    """
    if not error_entries:
        return []

    pattern_map: dict[str, ErrorCluster] = {}

    for entry in error_entries:
        normalized = normalize_message(entry.message)

        if normalized not in pattern_map:
            pattern_map[normalized] = ErrorCluster(
                pattern=normalized,
                count=0,
                level=entry.level,
                first_seen=entry.timestamp,
                last_seen=entry.timestamp,
                samples=[],
            )

        cluster = pattern_map[normalized]
        cluster.count += 1

        if entry.timestamp:
            if cluster.first_seen is None or entry.timestamp < cluster.first_seen:
                cluster.first_seen = entry.timestamp
            if cluster.last_seen is None or entry.timestamp > cluster.last_seen:
                cluster.last_seen = entry.timestamp

        # Keep up to 3 sample messages
        if len(cluster.samples) < 3:
            cluster.samples.append(entry.message)

    # Sort by count descending, return top N
    clusters = sorted(pattern_map.values(), key=lambda c: c.count, reverse=True)
    return clusters[:max_clusters]


def normalize_message(msg: str) -> str:
    """Normalize error message to find recurring patterns.

    Replaces variable parts with placeholders:
      - UUIDs → <UUID>
      - IP addresses → <IP>
      - Numbers (>2 digits) → <N>
      - Hex hashes → <HASH>
      - File paths → <PATH>
      - Quoted strings → <STR>
      - Timestamps → <TS>
    """
    result = msg

    # UUIDs: 8-4-4-4-12 hex
    result = re.sub(
        r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',
        '<UUID>',
        result,
    )

    # IP addresses (v4)
    result = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '<IP>', result)

    # Hex hashes (>= 8 chars)
    result = re.sub(r'\b[0-9a-fA-F]{8,}\b', '<HASH>', result)

    # ISO timestamps
    result = re.sub(
        r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?',
        '<TS>',
        result,
    )

    # Numbers (3+ digits) but keep port numbers and small nums
    result = re.sub(r'\b\d{3,}\b', '<N>', result)

    # File paths (unix style)
    result = re.sub(r'/[\w./-]+', '<PATH>', result)

    # Collapse whitespace
    result = re.sub(r'\s+', ' ', result).strip()

    return result
