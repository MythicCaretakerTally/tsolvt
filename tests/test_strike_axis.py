# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from analytics import build_view
from charts import export_monitor_html
from viewport import calculate_strike_viewport


def _scripts(tmp_path: Path) -> list[str]:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    return re.findall(r"<script(?: [^>]*)?>(.*?)</script>", html, re.DOTALL)


def test_gex_and_dex_profile_use_strike_x_axis(tmp_path: Path) -> None:
    script = _scripts(tmp_path)[0]
    assert "function usesHorizontalStrikeAxis(model,view){return view==='profile'&&(model==='gex'||model==='dex')}" in script
    assert "drawHorizontalStrikeProfile(points,spot,levels,viewport" in script
    assert "[['call',p.call,'bar-pos',-1],['put',p.put,'bar-neg',1]]" in script
    assert "let xMin=Number(viewport?.y_min),xMax=Number(viewport?.y_max)" in script


def test_horizontal_axis_preserves_signed_exposure_and_zero_line(tmp_path: Path) -> None:
    script = _scripts(tmp_path)[0]
    assert "yMin=-maxExposure*1.12,yMax=maxExposure*1.12" in script
    assert "class:value===0?'zero':'grid'" in script
    assert "height:Math.max(1,Math.abs(y-zeroY))" in script
    assert "p.put,'bar-neg'" in script


def test_strike_overlays_move_to_vertical_lines(tmp_path: Path) -> None:
    script = _scripts(tmp_path)[0]
    assert "function drawHorizontalLevels" in script
    assert "x1:x,y1:pad.t,x2:x,y2:h-pad.b" in script
    assert "drawHorizontalLevels(el,levels,spot,{xMin,xMax,sx},pad,w,h)" in script


def test_gex_wall_l1_l2_overlays_are_gex_only_and_non_interactive(tmp_path: Path) -> None:
    script = "\n".join(_scripts(tmp_path))
    assert "['call_wall_l1',levels.call_wall_l1??levels.call_wall" in script
    assert "['call_wall_l2',levels.call_wall_l2" in script
    assert "['put_wall_l1',levels.put_wall_l1??levels.put_wall" in script
    assert "['put_wall_l2',levels.put_wall_l2" in script
    assert "if(state.model==='gex')raw.push" in script
    assert "'pointer-events':'none'" in script
    assert "wall-call-l2" in script and "wall-put-l2" in script


def test_asset_watermark_uses_display_name_and_is_decorative(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    script = "\n".join(_scripts(tmp_path))
    assert "function assetWatermarkText(asset)" in script
    assert "window.__assetDisplayNames" in script
    assert "drawAssetWatermark(svg,w,h,pad,state.last?.asset||$('asset')?.value)" in script
    assert "drawAssetWatermark(svg,w,h,pad,data.asset)" in script
    assert ".asset-watermark" in html
    assert "opacity:.05" in html
    assert "fontSize=Math.min(300,Math.max(160,Math.min(plotWidth,plotHeight)*.44))" in script
    assert "pointer-events:none" in html
    assert "aria-hidden" in script
    assert 'data-series="watermark"' not in html


def test_horizontal_ticks_width_and_tooltip_are_adaptive(tmp_path: Path) -> None:
    scripts = _scripts(tmp_path)
    base = scripts[0]
    compatibility = scripts[-1]
    for token in ("viewport?.tick_values", "medianGap", "strikeTickLabel", "Distance from Spot"):
        assert token in base
    assert "draw(data.points||[],metrics.spot,data.levels||{},data.chart_mode,data.viewport)" in compatibility


def test_model_gate_keeps_oi_vanna_and_charm_on_existing_orientation(tmp_path: Path) -> None:
    if shutil.which("node") is None:
        pytest.skip("node is required for the browser contract test")
    script = _scripts(tmp_path)[0]
    helper = next(line.strip() for line in script.splitlines() if line.strip().startswith("function usesHorizontalStrikeAxis"))
    node_code = (
        f"{helper}\n"
        "if(!usesHorizontalStrikeAxis('gex','profile'))process.exit(1);"
        "if(!usesHorizontalStrikeAxis('dex','profile'))process.exit(1);"
        "if(usesHorizontalStrikeAxis('oi','profile'))process.exit(1);"
        "if(usesHorizontalStrikeAxis('vanna','profile'))process.exit(1);"
        "if(usesHorizontalStrikeAxis('charm','profile'))process.exit(1);"
        "if(usesHorizontalStrikeAxis('gex','expiry'))process.exit(1);"
    )
    subprocess.run(["node", "-e", node_code], check=True, capture_output=True, text=True)


def test_orientation_does_not_change_gex_or_dex_analytics() -> None:
    rows = [
        {"strike": 100, "option_type": "C", "gex": 10.0, "dex": 3.0, "oi_normalized": 5.0},
        {"strike": 100, "option_type": "P", "gex": -4.0, "dex": -2.0, "oi_normalized": 4.0},
        {"strike": 110, "option_type": "C", "gex": 7.0, "dex": 1.0, "oi_normalized": 3.0},
    ]
    gex = build_view(rows, 100, "gex", asset="BTC")
    dex = build_view(rows, 100, "dex", asset="SPX")
    assert gex["metrics"]["net"] == sum(row["gex"] for row in rows)
    assert dex["metrics"]["net"] == sum(row["dex"] for row in rows)
    assert [(point["strike"], point["call"], point["put"]) for point in gex["points"]] == [
        (100.0, 10.0, -4.0),
        (110.0, 7.0, 0.0),
    ]


@pytest.mark.parametrize("asset,spot", [("BTC", 65000.0), ("SPX", 8000.0), ("NASDAQ", 700.0)])
def test_strike_viewport_remains_asset_agnostic(asset: str, spot: float) -> None:
    strikes = [spot * 0.95, spot, spot * 1.05]
    viewport = calculate_strike_viewport(strikes, [1.0, 10.0, 2.0], spot, "near", 10)
    assert viewport["y_min"] <= spot <= viewport["y_max"]
    assert viewport["tick_values"]
    assert asset in {"BTC", "SPX", "NASDAQ"}
