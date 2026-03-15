"""CLI entry point for log-lens."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console

from . import __version__
from .analyzers.core import analyze
from .demo import DEMOS
from .models import LogFormat
from .output.console import render_analysis
from .output.html_report import export_html
from .parsers.auto import collect_log_files, parse_files

console = Console()

_FORMAT_MAP = {
    "auto": None,
    "json": LogFormat.JSON,
    "apache": LogFormat.APACHE,
    "syslog": LogFormat.SYSLOG,
    "common": LogFormat.COMMON,
}


@click.group()
@click.version_option(__version__, prog_name="log-lens")
def cli():
    """🔍 log-lens — Application Log Analyzer.

    Parse, analyze, and visualize application logs. Supports JSON,
    Apache/Nginx, Syslog, and common text log formats. Detects error
    patterns, frequency spikes, HTTP latency issues, and generates
    interactive HTML dashboard reports.
    """


@cli.command()
@click.argument("path", type=click.Path(exists=True), default=".")
@click.option("--format", "fmt", type=click.Choice(["auto", "json", "apache", "syslog", "common"], case_sensitive=False), default="auto", help="Log format (auto-detected by default)")
@click.option("--html", type=click.Path(), help="Export HTML dashboard report")
@click.option("--top-errors", "-e", "top_errors", type=int, default=10, help="Number of top errors to show")
def analyze_cmd(path: str, fmt: str, html: str | None, top_errors: int):
    """Analyze log files — full analysis with all metrics.

    Examples:

        log-lens analyze .

        log-lens analyze /var/log/app.log

        log-lens analyze logs/ --format json --html report.html

        log-lens analyze access.log --format apache
    """
    log_format = _FORMAT_MAP.get(fmt)

    files = collect_log_files(path)
    if not files:
        console.print("[red]No log files found at the specified path.[/]")
        sys.exit(1)

    console.print(f"[dim]Scanning {len(files)} file(s)...[/]")

    entries, detected, total, failed, src_files = parse_files(files, log_format)

    if not entries:
        console.print("[yellow]No log entries could be parsed.[/]")
        return

    analysis = analyze(
        entries,
        format_detected=detected,
        total_lines=total,
        failed_lines=failed,
        source_files=src_files,
    )

    render_analysis(analysis)

    if html:
        export_html(analysis, html)
        console.print(f"[green]HTML report → {html}[/]")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--format", "fmt", type=click.Choice(["auto", "json", "apache", "syslog", "common"], case_sensitive=False), default="auto", help="Log format")
def errors(path: str, fmt: str):
    """Show only error analysis — top error patterns and clusters.

    Examples:

        log-lens errors app.log

        log-lens errors /var/log/ --format json
    """
    log_format = _FORMAT_MAP.get(fmt)
    files = collect_log_files(path)
    if not files:
        console.print("[red]No log files found.[/]")
        sys.exit(1)

    entries, detected, total, failed, src_files = parse_files(files, log_format)

    if not entries:
        console.print("[yellow]No log entries could be parsed.[/]")
        return

    analysis = analyze(entries, detected, total, failed, src_files)

    if not analysis.error_clusters:
        console.print("[green]No errors found! 🎉[/]")
        return

    from .output.console import _render_errors
    console.print(f"\n  [bold]Found {analysis.error_count:,} errors in {analysis.parsed_lines:,} log entries[/]")
    console.print(f"  [dim]Error rate: {analysis.error_rate:.2f}%[/]\n")
    _render_errors(analysis)


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--format", "fmt", type=click.Choice(["auto", "json", "apache", "syslog", "common"], case_sensitive=False), default="auto", help="Log format")
def timeline(path: str, fmt: str):
    """Show event timeline — events per hour with spike detection.

    Examples:

        log-lens timeline app.log

        log-lens timeline /var/log/nginx/ --format apache
    """
    log_format = _FORMAT_MAP.get(fmt)
    files = collect_log_files(path)
    if not files:
        console.print("[red]No log files found.[/]")
        sys.exit(1)

    entries, detected, total, failed, src_files = parse_files(files, log_format)

    if not entries:
        console.print("[yellow]No log entries could be parsed.[/]")
        return

    analysis = analyze(entries, detected, total, failed, src_files)

    from .output.console import _render_anomalies, _render_timeline
    console.print(f"\n  [bold]Timeline: {analysis.duration_str} duration, {analysis.events_per_second:.1f} events/sec[/]\n")
    _render_timeline(analysis)

    if analysis.anomalies:
        _render_anomalies(analysis)
    else:
        console.print("\n  [green]No anomalies detected.[/]")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--format", "fmt", type=click.Choice(["auto", "apache"], case_sensitive=False), default="auto", help="Log format")
def http(path: str, fmt: str):
    """Show HTTP analysis — status codes, latency, endpoints.

    Best used with Apache/Nginx access logs.

    Examples:

        log-lens http access.log

        log-lens http /var/log/nginx/ --format apache
    """
    log_format = _FORMAT_MAP.get(fmt)
    files = collect_log_files(path)
    if not files:
        console.print("[red]No log files found.[/]")
        sys.exit(1)

    entries, detected, total, failed, src_files = parse_files(files, log_format)

    if not entries:
        console.print("[yellow]No log entries could be parsed.[/]")
        return

    analysis = analyze(entries, detected, total, failed, src_files)

    if not analysis.http_stats or analysis.http_stats.total_requests == 0:
        console.print("[yellow]No HTTP data found. This command works best with access logs.[/]")
        return

    from .output.console import _render_http
    console.print(f"\n  [bold]HTTP Analysis: {analysis.http_stats.total_requests:,} requests[/]\n")
    _render_http(analysis)


@cli.command()
@click.option("--type", "demo_type", type=click.Choice(["all", "json", "apache", "syslog", "common"], case_sensitive=False), default="all", help="Demo type")
@click.option("--html", type=click.Path(), help="Export HTML report")
def demo(demo_type: str, html: str | None):
    """Run demo with sample log data.

    Examples:

        log-lens demo

        log-lens demo --type json

        log-lens demo --type apache --html demo-report.html
    """
    import tempfile

    console.print()
    console.print("[bold blue]🔍 log-lens — Demo Mode[/]")
    console.print("[dim]Analyzing sample log files...[/]\n")

    if demo_type == "all":
        demos = list(DEMOS.items())
    else:
        demos = [(demo_type, DEMOS[demo_type])]

    for name, (filename, content) in demos:
        console.print(f"\n[bold]━━━ {name.upper()} ({filename}) ━━━[/]\n")

        with tempfile.TemporaryDirectory() as tmpdir:
            fpath = Path(tmpdir) / filename
            fpath.write_text(content, encoding="utf-8")

            fmt_map = {
                "json": LogFormat.JSON,
                "apache": LogFormat.APACHE,
                "syslog": LogFormat.SYSLOG,
                "common": LogFormat.COMMON,
            }
            log_format = fmt_map.get(name)

            entries, detected, total, failed, src_files = parse_files([str(fpath)], log_format)

            if entries:
                analysis = analyze(entries, detected, total, failed, src_files)
                render_analysis(analysis)

                if html and name == demos[-1][0]:
                    export_html(analysis, html)
                    console.print(f"[green]HTML report → {html}[/]")
            else:
                console.print("[yellow]No entries parsed.[/]")
