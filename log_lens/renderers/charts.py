"""SVG chart renderers for HTML reports — zero dependencies."""

from __future__ import annotations


def sparkline_svg(values: list[int | float], width: int = 600, height: int = 100, color: str = "#3b82f6") -> str:
    """Generate an SVG sparkline chart."""
    if not values or max(values) == 0:
        return ""

    n = len(values)
    max_val = max(values)
    padding = 10

    # Chart dimensions
    cw = width - 2 * padding
    ch = height - 2 * padding

    # Build polyline points
    points = []
    for i, v in enumerate(values):
        x = padding + (i / max(n - 1, 1)) * cw
        y = padding + ch - (v / max_val) * ch
        points.append(f"{x:.1f},{y:.1f}")

    polyline = " ".join(points)

    # Area fill (same points + bottom corners)
    area_points = polyline + f" {padding + cw:.1f},{padding + ch:.1f} {padding:.1f},{padding + ch:.1f}"

    return f"""<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">
        <polygon points="{area_points}" fill="{color}" fill-opacity="0.15"/>
        <polyline points="{polyline}" fill="none" stroke="{color}" stroke-width="2"/>
    </svg>"""


def level_donut_svg(level_counts: dict[str, int], size: int = 200) -> str:
    """Generate an SVG donut chart for log level distribution."""
    if not level_counts:
        return ""

    total = sum(level_counts.values())
    if total == 0:
        return ""

    colors = {
        "FATAL": "#991b1b",
        "ERROR": "#ef4444",
        "WARN": "#eab308",
        "INFO": "#22c55e",
        "DEBUG": "#06b6d4",
        "TRACE": "#64748b",
        "UNKNOWN": "#475569",
    }

    cx, cy = size // 2, size // 2
    r = size // 2 - 10
    inner_r = r * 0.6  # donut hole

    import math

    segments = ""
    cumulative = 0
    for level in ("FATAL", "ERROR", "WARN", "INFO", "DEBUG", "TRACE", "UNKNOWN"):
        count = level_counts.get(level, 0)
        if count == 0:
            continue
        pct = count / total
        start_angle = cumulative * 2 * math.pi - math.pi / 2
        end_angle = (cumulative + pct) * 2 * math.pi - math.pi / 2
        cumulative += pct

        large_arc = 1 if pct > 0.5 else 0

        x1 = cx + r * math.cos(start_angle)
        y1 = cy + r * math.sin(start_angle)
        x2 = cx + r * math.cos(end_angle)
        y2 = cy + r * math.sin(end_angle)
        x3 = cx + inner_r * math.cos(end_angle)
        y3 = cy + inner_r * math.sin(end_angle)
        x4 = cx + inner_r * math.cos(start_angle)
        y4 = cy + inner_r * math.sin(start_angle)

        color = colors.get(level, "#475569")
        segments += (
            f'<path d="M{x1:.1f},{y1:.1f} A{r},{r} 0 {large_arc},1 {x2:.1f},{y2:.1f} '
            f'L{x3:.1f},{y3:.1f} A{inner_r},{inner_r} 0 {large_arc},0 {x4:.1f},{y4:.1f} Z" '
            f'fill="{color}"/>\n'
        )

    return f"""<svg width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg">
        {segments}
    </svg>"""
