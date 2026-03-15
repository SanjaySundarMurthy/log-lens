"""Rich console output for log-lens."""

from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..models import LEVEL_COLORS, LEVEL_ICONS, LogAnalysis, LogLevel

console = Console()


def render_analysis(analysis: LogAnalysis) -> None:
    """Render full log analysis to the terminal."""
    console.print()

    # ── Header Panel ──────────────────────────────────────────────
    grade_color = analysis.grade_color
    header = (
        f"[bold]log-lens[/] — Application Log Analyzer\n"
        f"[dim]Format:[/] {analysis.format_detected.value}  "
        f"[dim]Lines:[/] {analysis.parsed_lines:,}/{analysis.total_lines:,}  "
        f"[dim]Duration:[/] {analysis.duration_str}  "
        f"[dim]Health:[/] [{grade_color}]{analysis.health_grade} ({analysis.health_score}/100)[/{grade_color}]"
    )
    console.print(Panel(header, style="bold blue", padding=(0, 2)))

    # ── Summary Cards ─────────────────────────────────────────────
    _render_summary(analysis)

    # ── Level Distribution ────────────────────────────────────────
    _render_levels(analysis)

    # ── Top Errors ────────────────────────────────────────────────
    if analysis.error_clusters:
        _render_errors(analysis)

    # ── Timeline ──────────────────────────────────────────────────
    if analysis.events_per_hour:
        _render_timeline(analysis)

    # ── HTTP Stats ────────────────────────────────────────────────
    if analysis.http_stats:
        _render_http(analysis)

    # ── Anomalies ─────────────────────────────────────────────────
    if analysis.anomalies:
        _render_anomalies(analysis)

    # ── Source Files ──────────────────────────────────────────────
    if analysis.source_files:
        files = ", ".join(analysis.source_files[-5:])
        console.print(f"\n  [dim]Source files:[/] {files}")

    console.print()


def _render_summary(analysis: LogAnalysis) -> None:
    """Render summary metrics."""
    table = Table(box=box.SIMPLE, expand=True, show_header=False, padding=(0, 2))
    for _ in range(6):
        table.add_column(ratio=1, justify="center")

    err_rate = f"{analysis.error_rate:.1f}%"
    parse_rate = f"{analysis.parse_rate:.1f}%"
    eps = f"{analysis.events_per_second:.1f}"

    table.add_row(
        f"[bold]{analysis.parsed_lines:,}[/]\n[dim]parsed[/]",
        f"[bold]{analysis.error_count:,}[/]\n[dim]errors[/]",
        f"[bold]{analysis.warn_count:,}[/]\n[dim]warnings[/]",
        f"[bold]{err_rate}[/]\n[dim]error rate[/]",
        f"[bold]{eps}[/]\n[dim]events/sec[/]",
        f"[bold]{parse_rate}[/]\n[dim]parse rate[/]",
    )
    console.print(table)


def _render_levels(analysis: LogAnalysis) -> None:
    """Render log level distribution."""
    table = Table(title="[bold]Log Level Distribution[/]", box=box.ROUNDED, expand=True)
    table.add_column("Level", width=12)
    table.add_column("", width=3)
    table.add_column("Count", width=10, justify="right")
    table.add_column("Percentage", width=12, justify="right")
    table.add_column("Bar", ratio=1)

    total = analysis.parsed_lines or 1
    max_count = max(analysis.level_counts.values()) if analysis.level_counts else 1

    # Ordered display
    for level in (LogLevel.FATAL, LogLevel.ERROR, LogLevel.WARN, LogLevel.INFO, LogLevel.DEBUG, LogLevel.TRACE, LogLevel.UNKNOWN):
        count = analysis.level_counts.get(level.value, 0)
        if count == 0:
            continue
        pct = count / total * 100
        bar_len = int((count / max_count) * 30)
        bar = "█" * bar_len

        color = LEVEL_COLORS.get(level, "white")
        icon = LEVEL_ICONS.get(level, "")

        table.add_row(
            f"[{color}]{level.value}[/{color}]",
            icon,
            f"{count:,}",
            f"{pct:.1f}%",
            f"[{color}]{bar}[/{color}]",
        )

    console.print(table)


def _render_errors(analysis: LogAnalysis) -> None:
    """Render top error clusters."""
    table = Table(title="[bold]Top Error Patterns[/]", box=box.ROUNDED, expand=True)
    table.add_column("#", width=3, justify="right")
    table.add_column("Pattern", ratio=2)
    table.add_column("Count", width=8, justify="right")
    table.add_column("First Seen", width=18)
    table.add_column("Last Seen", width=18)

    for i, cluster in enumerate(analysis.error_clusters[:10], 1):
        first = cluster.first_seen.strftime("%Y-%m-%d %H:%M") if cluster.first_seen else "-"
        last = cluster.last_seen.strftime("%Y-%m-%d %H:%M") if cluster.last_seen else "-"
        pattern = cluster.pattern[:80] + ("…" if len(cluster.pattern) > 80 else "")

        table.add_row(
            str(i),
            f"[red]{pattern}[/]",
            f"[bold]{cluster.count:,}[/]",
            f"[dim]{first}[/]",
            f"[dim]{last}[/]",
        )

    console.print(table)


def _render_timeline(analysis: LogAnalysis) -> None:
    """Render ASCII timeline of events per hour."""
    if len(analysis.events_per_hour) < 2:
        return

    console.print("\n[bold]  📈 Event Timeline (per hour)[/]")

    max_count = max(analysis.events_per_hour.values())
    bar_max = 50

    items = list(analysis.events_per_hour.items())
    # Show last 24 hours if too many
    if len(items) > 24:
        items = items[-24:]

    for hour, count in items:
        bar_len = int((count / max_count) * bar_max) if max_count > 0 else 0
        bar = "█" * bar_len

        # Color based on relative volume
        ratio = count / max_count if max_count else 0
        if ratio > 0.8:
            color = "red"
        elif ratio > 0.5:
            color = "yellow"
        else:
            color = "green"

        # Shorten hour label
        label = hour[-5:] if len(hour) > 5 else hour
        console.print(f"  [dim]{label}[/] [{color}]{bar}[/{color}] {count:,}")


def _render_http(analysis: LogAnalysis) -> None:
    """Render HTTP statistics."""
    stats = analysis.http_stats
    if not stats:
        return

    console.print()
    table = Table(title="[bold]HTTP Status Codes[/]", box=box.ROUNDED)
    table.add_column("Status", width=8)
    table.add_column("Count", width=10, justify="right")
    table.add_column("Percentage", width=12, justify="right")
    table.add_column("Category", width=15)

    for status in sorted(stats.status_codes):
        count = stats.status_codes[status]
        pct = count / stats.total_requests * 100 if stats.total_requests else 0
        category, color = _status_category(status)

        table.add_row(
            f"[{color}]{status}[/{color}]",
            f"{count:,}",
            f"{pct:.1f}%",
            f"[{color}]{category}[/{color}]",
        )

    console.print(table)

    # Latency stats
    if stats.latencies_ms:
        console.print(
            f"\n  [bold]⏱ Latency:[/]  "
            f"avg={stats.avg_latency:.0f}ms  "
            f"p50={stats.p50_latency:.0f}ms  "
            f"p95={stats.p95_latency:.0f}ms  "
            f"p99={stats.p99_latency:.0f}ms"
        )

    # Top endpoints
    if stats.top_endpoints:
        ep_table = Table(title="[bold]Top Endpoints[/]", box=box.ROUNDED)
        ep_table.add_column("#", width=3, justify="right")
        ep_table.add_column("Endpoint", ratio=1)
        ep_table.add_column("Requests", width=10, justify="right")

        for i, (path, count) in enumerate(stats.top_endpoints[:10], 1):
            ep_table.add_row(str(i), path, f"{count:,}")

        console.print(ep_table)


def _render_anomalies(analysis: LogAnalysis) -> None:
    """Render detected anomalies."""
    table = Table(title="[bold]🔔 Detected Anomalies[/]", box=box.ROUNDED, expand=True)
    table.add_column("Severity", width=10)
    table.add_column("Time", width=18)
    table.add_column("Description", ratio=1)
    table.add_column("Value", width=10, justify="right")
    table.add_column("Baseline", width=10, justify="right")

    severity_colors = {"critical": "bold red", "high": "red", "medium": "yellow", "low": "blue"}

    for anomaly in analysis.anomalies[:10]:
        color = severity_colors.get(anomaly.severity, "white")
        table.add_row(
            f"[{color}]{anomaly.severity.upper()}[/{color}]",
            f"[dim]{anomaly.timestamp}[/]",
            anomaly.description,
            f"{anomaly.value:.0f}",
            f"{anomaly.baseline:.0f}",
        )

    console.print(table)


def _status_category(status: int) -> tuple[str, str]:
    """Get category name and color for HTTP status."""
    if status < 200:
        return "Informational", "dim"
    if status < 300:
        return "Success", "green"
    if status < 400:
        return "Redirect", "blue"
    if status < 500:
        return "Client Error", "yellow"
    return "Server Error", "red"
