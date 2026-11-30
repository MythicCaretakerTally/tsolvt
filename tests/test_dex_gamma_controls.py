from __future__ import annotations

import re
from pathlib import Path

from analytics import build_view
from charts import export_monitor_html


def _rows() -> list[dict[str, object]]:
    return [
        {"strike": 100.0, "option_type": "C", "gex": 10.0, "dex": 3.0, "oi_normalized": 5.0},
        {"strike": 100.0, "option_type": "P", "gex": -4.0, "dex": -2.0, "oi_normalized": 4.0},
        {"strike": 110.0, "option_type": "C", "gex": 7.0, "dex": 1.0, "oi_normalized": 3.0},
    ]


def _scripts(tmp_path: Path) -> list[str]:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    return re.findall(r"<script(?: [^>]*)?>(.*?)</script>", html, re.DOTALL)


def test_dex_profile_keeps_gamma_smooth_in_payload_without_rendering_it() -> None:
    view = build_view(_rows(), 100.0, "dex", viewport_mode="all", asset="SPX")
    assert view["unit"] == "USD"
    assert view["gamma_smooth_unit"] == "USD / 1% move"
    assert view["metrics"]["net"] == 2.0
    assert [point["total"] for point in view["points"]] == [1.0, 1.0]
    assert all(point["gamma_smooth"] is not None for point in view["points"])


def test_gex_and_dex_renderer_use_the_same_profile_without_dex_gamma_axis(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    script = _scripts(tmp_path)[-1]
    assert "showGamma=chartViewState.visibility.gamma&&model==='gex'" in script
    assert "Agg Gamma (Smooth)" in html
    assert "yaxis2" not in html


def test_legend_is_the_only_series_visibility_control(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    script = _scripts(tmp_path)[-1]
    for series in ("call", "put", "zero", "gamma"):
        assert f'data-series="{series}"' in html
    assert "legend-series" in html
    assert "chartViewState.visibility[key]=!chartViewState.visibility[key]" in script
    assert "redrawInteractiveChart()" in script
    assert 'id="series-call"' not in html
    assert 'id="series-put"' not in html
    assert 'id="series-zero"' not in html
    assert 'id="series-gamma"' not in html
    assert "DISPLAY" not in html


def test_box_zoom_and_reset_are_direct_chart_interactions(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    script = _scripts(tmp_path)[-1]
    assert "svg.setAttribute('data-drag-mode','zoom')" in script
    assert "dragmode:'zoom'" in script
    assert "box-zoom-selection" in script
    assert "chartViewState.manualViewport={xMin,xMax,yMin,yMax}" in script
    assert 'id="chart-reset-zoom"' in html
    assert "function resetChartZoom" in script
    assert 'id="zoom-in"' not in html
    assert 'id="zoom-out"' not in html
    assert "zoomInteractiveChart" not in html


def test_box_zoom_persists_until_structural_change_or_reset(tmp_path: Path) -> None:
    script = _scripts(tmp_path)[-1]
    assert "chartViewState.viewportKey!==key" in script
    assert "$('strike-view')?.value" in script
    assert "chartViewState.manualViewport=null" in script
    assert "window.__chartLastRange={xMin,xMax,yMin,yMax" in script
    assert "window.addEventListener('resize'" in script


def test_legend_controls_are_frontend_only_and_vex_uses_the_existing_vanna_key(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    script = _scripts(tmp_path)[-1]
    assert "fetch('/api" not in script[script.index("function bindLegendState"):script.index("function redrawInteractiveChart")]
    assert "['chex','CHEX']" in html
    assert 'data-model="vex"' not in html
