# free signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import re
from pathlib import Path

import pytest

from analytics import build_view, smooth_strike_series
from charts import export_monitor_html


@pytest.mark.parametrize(
    ("values", "expected_shape"),
    [
        ([4.0, 4.0, 4.0], "constant"),
        ([0.0, 10.0, 20.0], "increasing"),
        ([20.0, 10.0, 0.0], "decreasing"),
        ([0.0, 10.0, 0.0], "spike"),
        ([-10.0, -4.0, -1.0], "negative"),
        ([-5.0, 5.0, -5.0], "crossover"),
    ],
)
def test_smooth_strike_series_is_deterministic(values: list[float], expected_shape: str) -> None:
    result = smooth_strike_series([100.0, 200.0, 300.0], values)
    assert result == smooth_strike_series([100.0, 200.0, 300.0], values)
    assert all(value is not None for value in result)
    if expected_shape == "constant":
        assert result == values
    elif expected_shape == "increasing":
        assert result[0] < result[1] < result[2]
    elif expected_shape == "decreasing":
        assert result[0] > result[1] > result[2]
    elif expected_shape == "spike":
        assert 0 < result[0] < result[1] and 0 < result[2] < result[1]
    elif expected_shape == "negative":
        assert all(value is not None and value < 0 for value in result)
    else:
        assert result[0] < 0 < result[1] and result[2] < 0


def test_smooth_strike_series_handles_edges_missing_and_irregular_strikes() -> None:
    assert smooth_strike_series([100.0], [7.0]) == [7.0]
    two_points = smooth_strike_series([100.0, 500.0], [2.0, 8.0])
    assert len(two_points) == 2 and all(value is not None for value in two_points)
    assert smooth_strike_series([100.0, 200.0, 300.0], [1.0, None, 3.0])[1] is None
    irregular = smooth_strike_series([100.0, 101.0, 150.0, 300.0], [1.0, 2.0, 5.0, 3.0])
    assert len(irregular) == 4 and all(value is not None for value in irregular)
    separated_peaks = smooth_strike_series([100.0, 200.0, 300.0, 400.0, 500.0], [0.0, 10.0, 0.0, 8.0, 0.0])
    assert separated_peaks[1] > separated_peaks[0] and separated_peaks[3] > separated_peaks[2]


def _gex_rows() -> list[dict[str, object]]:
    return [
        {"strike": 90.0, "option_type": "C", "gex": 2.0, "oi_normalized": 4.0, "gamma": 0.1},
        {"strike": 90.0, "option_type": "P", "gex": -1.0, "oi_normalized": 4.0, "gamma": 0.1},
        {"strike": 100.0, "option_type": "C", "gex": 10.0, "oi_normalized": 5.0, "gamma": 0.1},
        {"strike": 110.0, "option_type": "P", "gex": -4.0, "oi_normalized": 3.0, "gamma": 0.1},
        {"strike": 120.0, "option_type": "C", "gex": 3.0, "oi_normalized": 2.0, "gamma": 0.1},
    ]


def test_gex_smooth_series_is_derived_without_changing_gex_analytics() -> None:
    rows = _gex_rows()
    view = build_view(rows, 100.0, "gex", viewport_mode="all", asset="BTC")
    assert [point["total"] for point in view["points"]] == [1.0, 10.0, -4.0, 3.0]
    assert [point["strike"] for point in view["points"] if point.get("gamma_smooth") is not None] == [90.0, 100.0, 110.0, 120.0]
    assert view["metrics"]["net"] == 10.0
    assert view["levels"]["gex_poc"] == 100.0
    assert view["levels"]["call_wall"] == 100.0
    assert view["levels"]["put_wall"] == 110.0


def test_missing_gex_is_not_converted_to_zero_in_smooth_series() -> None:
    rows = [{"strike": 100.0, "option_type": "C", "gex": None},
            {"strike": 110.0, "option_type": "C", "gex": 4.0}]
    view = build_view(rows, 100.0, "gex", viewport_mode="all")
    assert view["points"][0]["gamma_smooth"] is None
    assert view["points"][1]["gamma_smooth"] == 4.0


@pytest.mark.parametrize("asset", ["BTC", "SPX", "NASDAQ"])
def test_gex_smooth_series_is_asset_and_filter_compatible(asset: str) -> None:
    view = build_view(_gex_rows(), 100.0, "gex", viewport_mode="all", asset=asset)
    assert view["asset"] == asset
    assert all("gamma_smooth" in point for point in view["points"])


def test_monitor_adds_gex_smooth_trace_and_exposes_vex_visual_model(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    scripts = re.findall(r"<script(?: [^>]*)?>(.*?)</script>", html, re.DOTALL)
    assert "Agg Gamma (Smooth)" in html
    assert "gamma_smooth" in scripts[0]
    assert "class:'gamma-smooth'" in scripts[0]
    assert "sx(p.strike)" in scripts[0] and "sy(p.gamma_smooth)" in scripts[0]
    assert "svg.innerHTML=''" in scripts[0]
    assert "const GAMMA_MARKER_RADIUS=2.1,MODEL_BUTTONS=" in scripts[0]
    assert "['chex','CHEX']" in scripts[0]


def test_gamma_smooth_visual_style_is_thin_and_data_path_is_unchanged(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert ".gamma-smooth{stroke-width:1.35px;opacity:.88}" in html
    assert ".gamma-smooth-point{r:2.1px}" in html
    assert "gamma_smooth" in html


def test_header_uses_separate_brand_asset_and_description(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert 'class="title-brand">GEX</span>' in html
    assert 'id="monitor-title-asset" class="title-asset">BTC</span>' in html
    assert 'class="title-separator">·</span>' in html
    assert 'class="title-description">Options Positioning Monitor</span>' in html
    assert "titleAsset.textContent=String(data.asset||'BTC').toUpperCase()" in html
