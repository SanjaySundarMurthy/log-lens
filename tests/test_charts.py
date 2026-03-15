"""Tests for log_lens.renderers.charts — SVG chart generators."""

from __future__ import annotations

from log_lens.models import LogLevel
from log_lens.renderers.charts import level_donut_svg, sparkline_svg


class TestSparklineSvg:
    def test_basic(self):
        svg = sparkline_svg([1, 4, 2, 8, 3, 6])
        assert "<svg" in svg
        assert "</svg>" in svg

    def test_empty(self):
        svg = sparkline_svg([])
        assert svg == ""

    def test_single_value(self):
        svg = sparkline_svg([5])
        assert "<svg" in svg

    def test_all_zeros(self):
        svg = sparkline_svg([0, 0, 0, 0])
        assert svg == ""

    def test_custom_dimensions(self):
        svg = sparkline_svg([1, 2, 3], width=400, height=100)
        assert "400" in svg


class TestLevelDonutSvg:
    def test_basic(self):
        counts = {LogLevel.INFO: 80, LogLevel.ERROR: 15, LogLevel.WARN: 5}
        svg = level_donut_svg(counts)
        assert "<svg" in svg
        assert "</svg>" in svg

    def test_empty(self):
        svg = level_donut_svg({})
        assert svg == ""

    def test_single_level(self):
        svg = level_donut_svg({LogLevel.INFO: 100})
        assert "<svg" in svg

    def test_all_levels(self):
        counts = {
            LogLevel.TRACE: 10,
            LogLevel.DEBUG: 20,
            LogLevel.INFO: 50,
            LogLevel.WARN: 10,
            LogLevel.ERROR: 8,
            LogLevel.FATAL: 2,
        }
        svg = level_donut_svg(counts)
        assert "<svg" in svg
