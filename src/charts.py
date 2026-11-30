# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Plotly charts and export helpers, without business logic."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import plotly.graph_objects as go


def _base(title: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(template="plotly_dark", paper_bgcolor="black", plot_bgcolor="black", title=title,
                      height=850, margin={"t": 100, "b": 70, "l": 100, "r": 60}, barmode="relative")
    return fig


def oi_chart(rows: list[dict[str, Any]], spot: float, levels: dict[str, Any]) -> go.Figure:
    fig = _base("BTC Options — Open Interest por strike")
    strikes = sorted({float(row["strike"]) for row in rows})
    calls = [sum(float(row.get("call_oi", 0)) for row in rows if float(row["strike"]) == strike) for strike in strikes]
    puts = [sum(float(row.get("put_oi", 0)) for row in rows if float(row["strike"]) == strike) for strike in strikes]
    fig.add_trace(go.Bar(y=strikes, x=calls, name="CALL OI", orientation="h", marker_color="#00e676"))
    fig.add_trace(go.Bar(y=strikes, x=[-value for value in puts], name="PUT OI", orientation="h", marker_color="#ff5252"))
    _lines(fig, spot, levels)
    fig.update_layout(xaxis_title="OI (BTC)", yaxis_title="Strike (USD)", hovermode="y unified")
    return fig


def gex_chart(rows: list[dict[str, Any]], spot: float, levels: dict[str, Any]) -> go.Figure:
    fig = _base("BTC Options — Net GEX por strike")
    strikes = sorted({float(row["strike"]) for row in rows})
    values = [sum(float(row.get("net_gex", 0)) for row in rows if float(row["strike"]) == strike) for strike in strikes]
    fig.add_trace(go.Bar(y=strikes, x=values, name="Net GEX (USD / movimento)", orientation="h",
                         marker_color=["#ff5252" if value < 0 else "#00e676" for value in values]))
    _lines(fig, spot, levels)
    fig.update_layout(xaxis_title="Net GEX (USD)", yaxis_title="Strike (USD)")
    return fig


def _lines(fig: go.Figure, spot: float, levels: dict[str, Any]) -> None:
    fig.add_hline(y=spot, line_color="cyan", line_dash="dash", annotation_text=f"Spot ${spot:,.0f}")
    for key, color, label in (("oi_poc", "magenta", "OI POC"), ("gex_poc", "yellow", "GEX POC")):
        value = levels.get(key)
        if value is not None:
            fig.add_hline(y=float(value), line_color=color, line_dash="dot", annotation_text=f"{label} ${float(value):,.0f}")
    area = levels.get("value_area")
    if area:
        fig.add_hrect(y0=float(area[0]), y1=float(area[1]), fillcolor="yellow", opacity=.1, line_width=0, annotation_text="Value Area 70%")


def export_html(figures: dict[str, go.Figure], summary: dict[str, Any], path: str | Path, refresh_seconds: int | None = None) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    blocks = [f"<h1>BTC GEX</h1><pre>{summary}</pre>"]
    for name, figure in figures.items():
        blocks.append(f"<h2>{name.upper()}</h2>{figure.to_html(full_html=False, include_plotlyjs=(len(blocks) == 1))}")
    refresh = f'<meta http-equiv="refresh" content="{refresh_seconds}">' if refresh_seconds and refresh_seconds > 0 else ""
    target.write_text("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>" + refresh + "</head><body style='background:#000;color:#fff'>" + "".join(blocks) + "</body></html>")
    return target


def export_monitor_html(path: str | Path = "data/monitor.html") -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        from .monitor_template import MONITOR_HTML
    except ImportError:
        from monitor_template import MONITOR_HTML  # type: ignore[no-redef]
    target.write_text(MONITOR_HTML)
    return target


def export_json(rows: Any, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, indent=2, default=str))
    return target


def export_csv(rows: list[dict[str, Any]], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    with target.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return target


def export_png(fig: go.Figure, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        fig.write_image(target)
    except (ValueError, ImportError) as exc:
        raise RuntimeError("PNG export requires the kaleido package") from exc
    return target
