"""HTML report generator for log-lens — interactive dashboard."""

from __future__ import annotations

import html as _html
from pathlib import Path

from ..models import LogAnalysis


def _css() -> str:
    return """
    :root { --bg: #0f172a; --surface: #1e293b; --border: #334155; --text: #e2e8f0; --muted: #94a3b8; --accent: #3b82f6; }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 2rem; }
    .container { max-width: 1300px; margin: 0 auto; }
    h1 { font-size: 1.8rem; margin-bottom: .3rem; }
    h2 { font-size: 1.2rem; margin: 1.6rem 0 .7rem; color: var(--accent); }
    .subtitle { color: var(--muted); margin-bottom: 1.5rem; }
    .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: .8rem; margin-bottom: 1.5rem; }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: .75rem; padding: 1rem; text-align: center; }
    .card .value { font-size: 2rem; font-weight: 700; }
    .card .label { color: var(--muted); font-size: .8rem; margin-top: .2rem; }
    .grade { font-size: 3rem; font-weight: 800; }
    .grade-a { color: #22c55e; } .grade-b { color: #3b82f6; } .grade-c { color: #eab308; } .grade-d { color: #f97316; } .grade-f { color: #ef4444; }
    table { width: 100%; border-collapse: collapse; margin-bottom: 1.2rem; }
    th { background: var(--surface); text-align: left; padding: .5rem .7rem; font-size: .78rem; text-transform: uppercase; color: var(--muted); border-bottom: 2px solid var(--border); }
    td { padding: .45rem .7rem; border-bottom: 1px solid var(--border); font-size: .88rem; }
    tr:hover td { background: rgba(59,130,246,.06); }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: .76rem; font-weight: 600; color: #fff; }
    .badge-error { background: #ef4444; } .badge-warn { background: #eab308; } .badge-info { background: #22c55e; }
    .badge-fatal { background: #991b1b; } .badge-debug { background: #06b6d4; } .badge-trace { background: #64748b; }
    .badge-ok { background: #22c55e; } .badge-4xx { background: #eab308; } .badge-5xx { background: #ef4444; }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }
    @media (max-width: 768px) { .two-col { grid-template-columns: 1fr; } }
    .bar-container { background: var(--surface); border-radius: .5rem; overflow: hidden; margin: .3rem 0; }
    .bar { height: 24px; border-radius: .5rem; display: flex; align-items: center; padding: 0 8px; font-size: .75rem; color: #fff; font-weight: 600; }
    .timeline-svg { background: var(--surface); border-radius: .75rem; padding: 1rem; margin: 1rem 0; }
    .footer { text-align: center; color: var(--muted); font-size: .78rem; margin-top: 2rem; padding-top: 1rem; border-top: 1px solid var(--border); }
    .anomaly-row { border-left: 3px solid; padding-left: .5rem; }
    .sev-critical { border-color: #ef4444; } .sev-high { border-color: #f97316; } .sev-medium { border-color: #eab308; } .sev-low { border-color: #3b82f6; }
    """


_LEVEL_BADGE_COLORS: dict[str, str] = {
    "FATAL": "#991b1b",
    "ERROR": "#ef4444",
    "WARN": "#eab308",
    "INFO": "#22c55e",
    "DEBUG": "#06b6d4",
    "TRACE": "#64748b",
    "UNKNOWN": "#475569",
}

_STATUS_COLORS: dict[str, str] = {
    "2xx": "#22c55e",
    "3xx": "#3b82f6",
    "4xx": "#eab308",
    "5xx": "#ef4444",
}


def export_html(analysis: LogAnalysis, output_path: str) -> str:
    """Generate a complete HTML report."""
    grade_class = f"grade-{analysis.health_grade[0].lower()}"

    # Summary cards
    cards = f"""
    <div class="cards">
        <div class="card"><div class="grade {grade_class}">{analysis.health_grade}</div><div class="label">Health ({analysis.health_score}/100)</div></div>
        <div class="card"><div class="value">{analysis.parsed_lines:,}</div><div class="label">Parsed Lines</div></div>
        <div class="card"><div class="value">{analysis.error_count:,}</div><div class="label">Errors</div></div>
        <div class="card"><div class="value">{analysis.warn_count:,}</div><div class="label">Warnings</div></div>
        <div class="card"><div class="value">{analysis.error_rate:.1f}%</div><div class="label">Error Rate</div></div>
        <div class="card"><div class="value">{analysis.events_per_second:.1f}</div><div class="label">Events/sec</div></div>
        <div class="card"><div class="value">{analysis.duration_str}</div><div class="label">Duration</div></div>
        <div class="card"><div class="value">{len(analysis.anomalies)}</div><div class="label">Anomalies</div></div>
    </div>
    """

    # Level distribution bars
    levels_html = _build_level_bars(analysis)

    # Timeline sparkline
    timeline_html = _build_timeline(analysis)

    # Error clusters table
    errors_html = _build_errors_table(analysis)

    # HTTP stats
    http_html = _build_http_section(analysis)

    # Anomalies
    anomalies_html = _build_anomalies(analysis)

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>log-lens · Log Analysis Report</title>
    <style>{_css()}</style>
</head>
<body>
<div class="container">
    <h1>🔍 log-lens</h1>
    <p class="subtitle">Log Analysis Report · {_html.escape(analysis.format_detected.value)} · {len(analysis.source_files)} file(s)</p>
    {cards}
    <div class="two-col">
        <div>{levels_html}</div>
        <div>{timeline_html}</div>
    </div>
    {errors_html}
    {http_html}
    {anomalies_html}
    <div class="footer">Generated by log-lens · Application Log Analyzer</div>
</div>
</body>
</html>"""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(page, encoding="utf-8")
    return output_path


def _build_level_bars(analysis: LogAnalysis) -> str:
    """Build level distribution horizontal bars."""
    if not analysis.level_counts:
        return ""

    total = analysis.parsed_lines or 1
    bars = ""
    for level_name in ("FATAL", "ERROR", "WARN", "INFO", "DEBUG", "TRACE", "UNKNOWN"):
        count = analysis.level_counts.get(level_name, 0)
        if count == 0:
            continue
        pct = count / total * 100
        color = _LEVEL_BADGE_COLORS.get(level_name, "#475569")
        width = max(pct, 2)  # at least 2% width for visibility
        bars += f"""
        <div style="margin-bottom:.4rem;">
            <div style="display:flex;justify-content:space-between;font-size:.8rem;margin-bottom:.15rem;">
                <span><span class="badge" style="background:{color}">{level_name}</span></span>
                <span style="color:var(--muted)">{count:,} ({pct:.1f}%)</span>
            </div>
            <div class="bar-container">
                <div class="bar" style="width:{width:.1f}%;background:{color}">{pct:.1f}%</div>
            </div>
        </div>"""

    return f"<h2>Log Level Distribution</h2>{bars}"


def _build_timeline(analysis: LogAnalysis) -> str:
    """Build timeline visualization."""
    if len(analysis.events_per_hour) < 2:
        return ""

    items = list(analysis.events_per_hour.items())
    if len(items) > 24:
        items = items[-24:]

    max_val = max(v for _, v in items) if items else 1

    bars = ""
    for hour, count in items:
        pct = count / max_val * 100 if max_val else 0
        label = hour[-5:] if len(hour) > 5 else hour
        color = "#ef4444" if pct > 80 else "#eab308" if pct > 50 else "#22c55e"
        bars += f"""
        <div style="display:flex;align-items:center;gap:.5rem;margin-bottom:.2rem;">
            <span style="width:45px;font-size:.75rem;color:var(--muted);text-align:right">{label}</span>
            <div style="flex:1;background:var(--bg);border-radius:3px;overflow:hidden;height:18px">
                <div style="width:{pct:.1f}%;background:{color};height:100%;border-radius:3px"></div>
            </div>
            <span style="width:50px;font-size:.75rem;color:var(--muted);text-align:right">{count:,}</span>
        </div>"""

    return f"<h2>📈 Event Timeline</h2><div class='timeline-svg'>{bars}</div>"


def _build_errors_table(analysis: LogAnalysis) -> str:
    """Build error clusters table."""
    if not analysis.error_clusters:
        return ""

    rows = ""
    for i, cluster in enumerate(analysis.error_clusters[:15], 1):
        first = cluster.first_seen.strftime("%Y-%m-%d %H:%M") if cluster.first_seen else "-"
        last = cluster.last_seen.strftime("%Y-%m-%d %H:%M") if cluster.last_seen else "-"
        pattern = _html.escape(cluster.pattern[:100])
        rows += f"""<tr>
            <td>{i}</td>
            <td style="color:#ef4444;font-weight:600">{pattern}</td>
            <td style="text-align:right;font-weight:700">{cluster.count:,}</td>
            <td style="color:var(--muted)">{first}</td>
            <td style="color:var(--muted)">{last}</td>
        </tr>"""

    return f"""
    <h2>❌ Top Error Patterns</h2>
    <table>
        <thead><tr><th>#</th><th>Pattern</th><th style="text-align:right">Count</th><th>First Seen</th><th>Last Seen</th></tr></thead>
        <tbody>{rows}</tbody>
    </table>"""


def _build_http_section(analysis: LogAnalysis) -> str:
    """Build HTTP analysis section."""
    stats = analysis.http_stats
    if not stats or stats.total_requests == 0:
        return ""

    # Status code table
    status_rows = ""
    for status in sorted(stats.status_codes):
        count = stats.status_codes[status]
        pct = count / stats.total_requests * 100
        cat = f"{status // 100}xx"
        color = _STATUS_COLORS.get(cat, "#475569")
        status_rows += f"""<tr>
            <td><span class="badge" style="background:{color}">{status}</span></td>
            <td style="text-align:right">{count:,}</td>
            <td style="text-align:right">{pct:.1f}%</td>
        </tr>"""

    # Latency section
    latency_html = ""
    if stats.latencies_ms:
        latency_html = f"""
        <h2>⏱ Latency</h2>
        <div class="cards">
            <div class="card"><div class="value">{stats.avg_latency:.0f}ms</div><div class="label">Average</div></div>
            <div class="card"><div class="value">{stats.p50_latency:.0f}ms</div><div class="label">P50</div></div>
            <div class="card"><div class="value">{stats.p95_latency:.0f}ms</div><div class="label">P95</div></div>
            <div class="card"><div class="value">{stats.p99_latency:.0f}ms</div><div class="label">P99</div></div>
        </div>"""

    # Top endpoints
    ep_rows = ""
    for i, (path, count) in enumerate(stats.top_endpoints[:10], 1):
        ep_rows += f"<tr><td>{i}</td><td>{_html.escape(path)}</td><td style='text-align:right'>{count:,}</td></tr>"

    endpoints_html = ""
    if ep_rows:
        endpoints_html = f"""
        <h2>🔗 Top Endpoints</h2>
        <table><thead><tr><th>#</th><th>Endpoint</th><th style="text-align:right">Requests</th></tr></thead>
        <tbody>{ep_rows}</tbody></table>"""

    return f"""
    <h2>🌐 HTTP Analysis</h2>
    <div class="cards">
        <div class="card"><div class="value">{stats.total_requests:,}</div><div class="label">Total Requests</div></div>
        <div class="card"><div class="value">{stats.success_rate:.1f}%</div><div class="label">Success Rate</div></div>
        <div class="card"><div class="value">{stats.server_error_count:,}</div><div class="label">5xx Errors</div></div>
        <div class="card"><div class="value">{stats.client_error_count:,}</div><div class="label">4xx Errors</div></div>
    </div>
    <table><thead><tr><th>Status</th><th style="text-align:right">Count</th><th style="text-align:right">%</th></tr></thead>
    <tbody>{status_rows}</tbody></table>
    {latency_html}
    {endpoints_html}"""


def _build_anomalies(analysis: LogAnalysis) -> str:
    """Build anomalies section."""
    if not analysis.anomalies:
        return ""

    rows = ""
    for a in analysis.anomalies[:10]:
        sev_class = f"sev-{a.severity}"
        sev_colors = {"critical": "#ef4444", "high": "#f97316", "medium": "#eab308", "low": "#3b82f6"}
        color = sev_colors.get(a.severity, "#475569")
        rows += f"""<tr class="anomaly-row {sev_class}">
            <td><span class="badge" style="background:{color}">{a.severity.upper()}</span></td>
            <td>{a.timestamp}</td>
            <td>{_html.escape(a.description)}</td>
            <td style="text-align:right">{a.value:.0f}</td>
            <td style="text-align:right">{a.baseline:.0f}</td>
        </tr>"""

    return f"""
    <h2>🔔 Detected Anomalies</h2>
    <table>
        <thead><tr><th>Severity</th><th>Time</th><th>Description</th><th style="text-align:right">Value</th><th style="text-align:right">Baseline</th></tr></thead>
        <tbody>{rows}</tbody>
    </table>"""
