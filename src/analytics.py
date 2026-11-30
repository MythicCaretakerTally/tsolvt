# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Filtering, quantitative aggregation and level calculations for the monitor API."""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

try:
    from .assets import canonical_asset, resolve_data_source
    from .levels import profile_levels
    from .viewport import calculate_strike_viewport
except ImportError:
    from assets import canonical_asset, resolve_data_source  # type: ignore[no-redef]
    from levels import profile_levels  # type: ignore[no-redef]
    from viewport import calculate_strike_viewport  # type: ignore[no-redef]

MODELS = ("gex", "oi", "dex", "vanna", "chex", "charm")
MODEL_FIELDS = {"gex": "gex", "oi": "oi_normalized", "dex": "dex", "vanna": "vex_usd_1vol", "chex": "chex_usd_1day", "charm": "charm_exposure"}
MODEL_UNITS = {"gex": "USD / 1% move", "oi": "normalized OI", "dex": "USD", "vanna": "USD / 1 vol pt", "chex": "USD / calendar day", "charm": "OI*Δ/day"}
MODEL_LABELS = {"gex": "GEX", "oi": "OI", "dex": "DEX", "vanna": "VEX", "chex": "CHEX", "charm": "CHARM"}
GAMMA_SMOOTH_BANDWIDTH_STEPS = 1.5


def smooth_strike_series(strikes: Sequence[float], values: Sequence[float | None],
                         bandwidth_steps: float = GAMMA_SMOOTH_BANDWIDTH_STEPS) -> list[float | None]:
    """Smooth an ordered strike series with an irregular-grid triangular kernel.

    The result is ordered by strike, uses only finite observations, and keeps
    missing observations as ``None`` rather than treating them as zero.
    """
    if len(strikes) != len(values):
        raise ValueError("strikes and values must have the same length")
    pairs = sorted((float(strike), None if value is None else float(value)) for strike, value in zip(strikes, values))
    if not pairs:
        return []
    gaps = [right - left for (left, _), (right, _) in pairwise(pairs) if right > left]
    median_gap = sorted(gaps)[len(gaps) // 2] if gaps else 1.0
    bandwidth = median_gap * max(float(bandwidth_steps), 0.5)
    if not math.isfinite(bandwidth) or bandwidth <= 0:
        bandwidth = 1.0
    result: list[float | None] = []
    for strike, value in pairs:
        if value is None or not math.isfinite(float(value)):
            result.append(None)
            continue
        weighted_sum = 0.0
        weight_total = 0.0
        for neighbor_strike, neighbor_value in pairs:
            if neighbor_value is None or not math.isfinite(float(neighbor_value)):
                continue
            weight = max(0.0, 1.0 - abs(strike - neighbor_strike) / bandwidth)
            if weight:
                weighted_sum += float(neighbor_value) * weight
                weight_total += weight
        result.append(weighted_sum / weight_total if weight_total else float(value))
    return result


def aggregate_gamma_by_strike(rows: list[dict[str, Any]]) -> list[tuple[float, float]]:
    """Aggregate the existing GEX-compatible gamma exposure by strike.

    ``gex`` already applies gamma, eligible OI, multiplier and the configured
    move scaling. Raw unit gamma is intentionally not mixed into the profile.
    """
    grouped: dict[float, float] = defaultdict(float)
    for row in rows:
        value = row.get("gex")
        if value is None:
            continue
        try:
            strike = float(row["strike"])
            exposure = float(value)
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(strike) and math.isfinite(exposure):
            grouped[strike] += exposure
    return sorted(grouped.items())


def gamma_smooth_by_strike(rows: list[dict[str, Any]]) -> dict[float, float]:
    """Return the smoothed, GEX-compatible gamma exposure keyed by strike."""
    series = aggregate_gamma_by_strike(rows)
    if not series:
        return {}
    strikes = [strike for strike, _ in series]
    values = [value for _, value in series]
    smoothed = smooth_strike_series(strikes, values)
    return {strike: value for strike, value in zip(strikes, smoothed) if value is not None}


def _row_value(row: dict[str, Any], model: str) -> float | None:
    field = MODEL_FIELDS[model]
    value = row.get(field)
    if value is None and model == "charm":
        value = row.get(model)
    if value is None and model == "oi":
        value = row.get("open_interest")
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def filter_rows(rows: list[dict[str, Any]], expiry: str = "all",
                strike_mode: str = "all", range_pct: float = 10, strike_min: float | None = None,
                strike_max: float | None = None, single_strike: float | None = None,
                spot: float | None = None, material_threshold: float = 0.05, model: str = "gex",
                asset: str = "BTC") -> list[dict[str, Any]]:
    selected_asset = canonical_asset(asset)
    expected_source = resolve_data_source(selected_asset)
    result = [row for row in rows
              if str(row.get("exchange") or row.get("source", "DERIBIT")).upper() == expected_source
              and canonical_asset(str(row.get("asset") or row.get("underlying") or selected_asset)) == selected_asset]
    if expiry.lower() not in {"all", "custom"}:
        result = [row for row in result if _expiry_match(str(row.get("expiry", "")), expiry.lower())]
    reference = spot or next((row.get("spot") for row in result if row.get("spot") is not None), None)
    if strike_mode == "near" and reference is not None:
        result = [row for row in result if abs(float(row["strike"]) / float(reference) - 1) <= range_pct / 100 + 1e-12]
    elif strike_mode == "custom" and strike_min is not None and strike_max is not None:
        result = [row for row in result if strike_min <= float(row["strike"]) <= strike_max]
    elif strike_mode == "single" and single_strike is not None:
        result = [row for row in result if float(row["strike"]) == float(single_strike)]
    elif strike_mode == "material":
        result = _material_rows(result, material_threshold, model)
    return result


def _material_rows(rows: list[dict[str, Any]], threshold: float, model: str) -> list[dict[str, Any]]:
    by_strike: dict[float, float] = defaultdict(float)
    for row in rows:
        value = abs(_row_value(row, model) or 0)
        by_strike[float(row["strike"])] += value
    if not by_strike:
        return []
    cutoff = max(by_strike.values()) * max(0.0, threshold)
    return [row for row in rows if by_strike[float(row["strike"])] >= cutoff]


def _expiry_match(value: str, selection: str) -> bool:
    date = None
    try:
        date = datetime.fromisoformat(value).date()
    except ValueError:
        for fmt in ("%d%b%y", "%d%b%Y", "%y%m%d"):
            try:
                date = datetime.strptime(value.upper(), fmt).replace(tzinfo=UTC).date()
                break
            except ValueError:
                pass
    if date is None:
        return selection in {"week", "monthly"}
    if selection.startswith("date:"):
        return date.isoformat() == selection.removeprefix("date:")
    days = (date - datetime.now(UTC).date()).days
    if selection == "d0":
        return days == 0
    if selection == "d1":
        return days == 1
    if selection == "week":
        return 0 <= days <= 7
    if selection == "monthly":
        return date.month == datetime.now(UTC).month
    return True


def gamma_flip(strikes: list[float], values: list[float]) -> float | None:
    """Return an estimated in-range zero crossing; never extrapolate."""
    pairs = sorted(zip(strikes, values))
    for (left_strike, left), (right_strike, right) in pairwise(pairs):
        if left == 0:
            return left_strike
        if left * right < 0:
            fraction = abs(left) / (abs(left) + abs(right))
            return left_strike + (right_strike - left_strike) * fraction
        if right == 0:
            return right_strike
    return pairs[0][0] if pairs and pairs[0][1] == 0 else None


def _wall_ranking(rows: list[dict[str, Any]], option_type: str) -> list[float]:
    grouped: dict[float, float] = defaultdict(float)
    for row in rows:
        if row.get("option_type") == option_type and row.get("gex") is not None:
            grouped[float(row["strike"])] += abs(float(row["gex"]))
    return [strike for strike, _ in sorted(grouped.items(), key=lambda item: -item[1])]


def _wall(rows: list[dict[str, Any]], option_type: str) -> float | None:
    ranking = _wall_ranking(rows, option_type)
    return ranking[0] if ranking else None


def _poc(strikes: list[float], values: list[float]) -> float | None:
    return strikes[max(range(len(strikes)), key=lambda idx: abs(values[idx]))] if strikes and values else None


def _cards(rows: list[dict[str, Any]], model: str, levels: dict[str, Any], spot: float | None) -> list[dict[str, Any]]:
    values = [_row_value(row, model) for row in rows]
    available = [value for value in values if value is not None]
    total = sum(available)
    positive = sum(value for value in available if value > 0)
    negative = sum(value for value in available if value < 0)
    by_strike: dict[float, float] = defaultdict(float)
    oi_calls = 0.0; oi_puts = 0.0
    for row in rows:
        value = _row_value(row, model)
        if value is not None:
            by_strike[float(row["strike"])] += value
        oi = row.get("oi_normalized", row.get("open_interest"))
        if oi is not None:
            if row.get("option_type") == "C": oi_calls += float(oi)
            else: oi_puts += float(oi)
    poc = _poc(list(by_strike), list(by_strike.values()))
    coverage = f"{len(available)}/{len(rows)}" if rows else "0/0"
    if model == "gex":
        specs = [("Net GEX", total, MODEL_UNITS[model]), ("GEX POC", levels.get("gex_poc"), "USD strike"), ("Gamma Flip", levels.get("gamma_flip"), "USD strike"), ("Call Wall", levels.get("call_wall"), "USD strike"), ("Put Wall", levels.get("put_wall"), "USD strike")]
    elif model == "oi":
        specs = [("Total OI", total, MODEL_UNITS[model]), ("OI POC", levels.get("oi_poc"), "USD strike"), ("Call OI", oi_calls, MODEL_UNITS[model]), ("Put OI", oi_puts, MODEL_UNITS[model]), ("Put/Call Ratio", oi_puts / oi_calls if oi_calls else None, "ratio")]
    elif model == "dex":
        specs = [("Net DEX", total, MODEL_UNITS[model]), ("Positive DEX", positive, MODEL_UNITS[model]), ("Negative DEX", negative, MODEL_UNITS[model]), ("DEX POC", poc, "USD strike"), ("Coverage", coverage, "rows")]
    elif model == "vanna":
        specs = [("Net VEX", total, MODEL_UNITS[model]), ("Positive VEX", positive, MODEL_UNITS[model]), ("Negative VEX", negative, MODEL_UNITS[model]), ("VEX POC", poc, "USD strike"), ("VEX Coverage", coverage, "rows")]
    elif model == "chex":
        specs = [("Net CHEX", total, MODEL_UNITS[model]), ("Positive CHEX", positive, MODEL_UNITS[model]), ("Negative CHEX", negative, MODEL_UNITS[model]), ("CHEX POC", poc, "USD strike"), ("CHEX Coverage", coverage, "rows")]
    else:
        specs = [(f"Net {MODEL_LABELS[model].title()}", total, MODEL_UNITS[model]), (f"Positive {MODEL_LABELS[model].title()}", positive, MODEL_UNITS[model]), (f"Negative {MODEL_LABELS[model].title()}", negative, MODEL_UNITS[model]), (f"{MODEL_LABELS[model].title()} POC", poc, "USD strike"), ("Coverage", coverage, "rows")]
    return [{"label": label, "value": value, "unit": unit} for label, value, unit in specs]


def _structure_cards(rows: list[dict[str, Any]], levels: dict[str, Any], spot: float | None,
                     asset: str = "BTC") -> list[dict[str, Any]]:
    gex = sum(float(row.get("gex") or 0) for row in rows if row.get("gex") is not None)
    oi = [float(row.get("oi_normalized") or row.get("open_interest") or 0) for row in rows]
    calls = sum(value for row, value in zip(rows, oi) if row.get("option_type") == "C")
    puts = sum(value for row, value in zip(rows, oi) if row.get("option_type") != "C")
    dex_values = [float(value) for row in rows if (value := row.get("dex")) is not None]
    return [
        {"label": f"{asset.upper()} Spot", "value": spot, "unit": "USD"},
        {"label": "Net GEX", "value": gex, "unit": MODEL_UNITS["gex"]},
        {"label": "GEX POC", "value": levels.get("gex_poc"), "unit": "USD strike"},
        {"label": "Call Wall", "value": levels.get("call_wall"), "unit": "USD strike"},
        {"label": "Put Wall", "value": levels.get("put_wall"), "unit": "USD strike"},
        {"label": "Total OI", "value": sum(oi), "unit": MODEL_UNITS["oi"]},
        {"label": "Gamma Flip", "value": levels.get("gamma_flip"), "unit": "USD strike"},
        {"label": "OI POC", "value": levels.get("oi_poc"), "unit": "USD strike"},
        {"label": "Put/Call Ratio", "value": puts / calls if calls else None, "unit": "ratio"},
        {"label": "Net DEX", "value": sum(dex_values) if dex_values else None, "unit": MODEL_UNITS["dex"]},
    ]


def _secondary(rows: list[dict[str, Any]], model: str) -> dict[str, Any]:
    by_expiry: dict[str, float] = defaultdict(float)
    for row in rows:
        value = _row_value(row, model)
        if value is not None:
            by_expiry[str(row.get("expiry", "unknown"))] += value
    return {"expiry_concentration": [{"expiry": key, "value": value} for key, value in sorted(by_expiry.items())]}


def build_view(rows: list[dict[str, Any]], spot: float | None, model: str,
               levels_source: dict[str, Any] | None = None, chart_mode: str = "profile",
               comparison: str = "absolute",
               viewport_mode: str = "auto", viewport_near_pct: float = 10.0,
               material_threshold: float = 0.02, asset: str = "BTC") -> dict[str, Any]:
    model = model.lower() if model.lower() in MODELS else "gex"
    grouped: dict[float, dict[str, Any]] = defaultdict(lambda: {"call": 0.0, "put": 0.0, "count": 0, "rows": []})
    for row in rows:
        strike = float(row["strike"]); item = grouped[strike]; value = _row_value(row, model)
        if value is not None:
            item["call" if row.get("option_type") == "C" else "put"] += value
        item["count"] += 1; item["rows"].append(row)
    points = [{"strike": strike, "call": value["call"], "put": value["put"], "total": value["call"] + value["put"], "count": value["count"]} for strike, value in sorted(grouped.items())]
    if model in {"gex", "dex"} and chart_mode == "profile":
        gamma_smooth = gamma_smooth_by_strike(rows)
        points = [{**point, "gamma_smooth": gamma_smooth.get(float(point["strike"]))} for point in points]
    if chart_mode == "expiry":
        by_expiry: dict[str, dict[str, Any]] = defaultdict(lambda: {"call": 0.0, "put": 0.0})
        for row in rows:
            value = _row_value(row, model)
            if value is None: continue
            item = by_expiry[str(row.get("expiry", "unknown"))]; key = "call" if row.get("option_type") == "C" else "put"; item[key] += value
        points = [{"strike": label, "label": label, "call": item["call"], "put": item["put"], "total": item["call"] + item["put"]} for label, item in sorted(by_expiry.items())]
    strikes = [float(x["strike"]) for x in points if isinstance(x["strike"], (int, float))]
    totals = [float(x["total"]) for x in points if isinstance(x["strike"], (int, float))]
    oi_totals = [sum(float(r.get("oi_normalized") or r.get("open_interest") or 0) for r in grouped[s]["rows"]) for s in strikes]
    levels = dict(levels_source or profile_levels(strikes, oi_totals, totals, float(spot or 0)))
    call_walls = _wall_ranking(rows, "C")
    put_walls = _wall_ranking(rows, "P")
    levels.update({
        "gamma_flip": gamma_flip(strikes, totals),
        "call_wall": call_walls[0] if call_walls else None,
        "put_wall": put_walls[0] if put_walls else None,
    })
    if model == "gex":
        levels.update({
            "call_wall_l1": call_walls[0] if call_walls else None,
            "call_wall_l2": call_walls[1] if len(call_walls) > 1 else None,
            "put_wall_l1": put_walls[0] if put_walls else None,
            "put_wall_l2": put_walls[1] if len(put_walls) > 1 else None,
        })
    if levels.get("value_area"):
        levels["val"], levels["vah"] = levels["value_area"]
    metrics = {"spot": spot, "count": len(rows), "model": model, "unit": MODEL_UNITS[model], "net": sum(_row_value(row, model) or 0 for row in rows), "coverage": f"{sum(_row_value(row, model) is not None for row in rows)}/{len(rows)}"}
    if model == "gex": metrics["net_gex"] = metrics["net"]
    if model == "oi": metrics["total_oi"] = metrics["net"]
    structure_cards = _structure_cards(rows, levels, spot, asset)
    cards = _cards(rows, model, levels, spot)
    viewport = calculate_strike_viewport(strikes, totals, spot, viewport_mode, viewport_near_pct, material_threshold)
    if chart_mode != "expiry" and viewport.get("y_min") is not None:
        points = [point for point in points if viewport["y_min"] <= float(point["strike"]) <= viewport["y_max"]]
    return {"model": model, "model_label": MODEL_LABELS[model], "unit": MODEL_UNITS[model], "gamma_smooth_unit": MODEL_UNITS["gex"] if model in {"gex", "dex"} and chart_mode == "profile" else None, "chart_mode": chart_mode, "comparison": comparison, "asset": str(asset).upper(), "points": points, "rows": rows, "levels": levels, "metrics": metrics, "cards": cards, "structure_cards": structure_cards, "secondary": _secondary(rows, model), "viewport": viewport, "legend": ["Call", "Put"]}


def apply_change(rows: list[dict[str, Any]], reference_rows: list[dict[str, Any]], model: str) -> list[dict[str, Any]]:
    field = MODEL_FIELDS[model]
    def row_key(row: dict[str, Any]) -> tuple[Any, ...]:
        return (row.get("exchange"), row.get("underlying"), row.get("expiry"), float(row.get("strike", 0)), row.get("option_type"), row.get("instrument"))
    previous = {row_key(row): row for row in reference_rows}
    changed: list[dict[str, Any]] = []
    for row in rows:
        old = previous.get(row_key(row), {})
        current = _row_value(row, model); prior = _row_value(old, model)
        value = None if current is None or prior is None else current - prior
        changed.append({**row, field: value, "change_value": value, "reference_value": prior})
    return changed
