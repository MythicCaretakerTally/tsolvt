"""Deterministic strike viewport and tick selection for the main chart."""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from typing import Any


def calculate_strike_ticks(y_min: float, y_max: float, strikes: list[float], max_labels: int = 14) -> list[float]:
    visible = sorted({float(strike) for strike in strikes if y_min <= float(strike) <= y_max})
    if not visible:
        return [y_min, y_max] if y_min != y_max else [y_min]
    step = max(1, math.ceil(len(visible) / max(2, max_labels)))
    ticks = visible[::step]
    if visible[-1] not in ticks:
        ticks.append(visible[-1])
    return ticks


def calculate_strike_viewport(
    strikes: list[float], exposures: list[float], spot: float | None,
    mode: str = "auto", near_pct: float = 10.0, material_threshold: float = 0.02,
    padding_strikes: int = 1, max_labels: int = 14,
) -> dict[str, Any]:
    """Return a y viewport without discarding the complete backend universe."""
    values = sorted({float(strike) for strike in strikes if math.isfinite(float(strike))})
    if not values:
        return {"mode": mode, "y_min": spot, "y_max": spot, "material_strikes": [], "tick_values": [], "dtick": None}
    magnitude = {float(strike): abs(float(exposure)) for strike, exposure in zip(strikes, exposures)}
    peak = max(magnitude.values(), default=0.0)
    threshold = peak * max(0.0, material_threshold)
    material = [strike for strike in values if magnitude.get(strike, 0.0) >= threshold and magnitude.get(strike, 0.0) > 0 and peak > 0]
    if mode == "all":
        focus = values
    elif mode == "near" and spot is not None:
        focus = [strike for strike in values if abs(strike / spot - 1.0) <= max(0.0, near_pct) / 100.0]
    elif mode == "auto":
        focus = material
    else:
        focus = material
    if not focus:
        anchor = spot if spot is not None else values[len(values) // 2]
        focus = [min(values, key=lambda strike: abs(strike - anchor))]
    low = min(focus)
    high = max(focus)
    if spot is not None:
        low, high = min(low, float(spot)), max(high, float(spot))
    left = max(0, bisect_left(values, low) - max(0, padding_strikes))
    right = min(len(values) - 1, bisect_right(values, high) - 1 + max(0, padding_strikes))
    y_min = min(values[left], low)
    y_max = max(values[right], high)
    if y_min == y_max:
        spacing = (values[1] - values[0]) if len(values) > 1 else max(1.0, y_min * 0.01)
        y_min -= spacing
        y_max += spacing
    ticks = calculate_strike_ticks(y_min, y_max, values, max_labels)
    dtick = min((right - left + 1) and max(1.0, (y_max - y_min) / max(1, len(ticks) - 1)), y_max - y_min)
    return {
        "mode": mode, "y_min": y_min, "y_max": y_max,
        "material_min": min(material) if material else None,
        "material_max": max(material) if material else None,
        "material_strikes": material, "tick_values": ticks, "dtick": dtick,
    }
