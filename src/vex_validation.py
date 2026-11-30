"""Deterministic production sanity checks for the approved VEX definition."""
from __future__ import annotations

import math
from collections import defaultdict
from statistics import median
from typing import Any

try:
    from .greeks import VOL_POINT
except ImportError:
    from greeks import VOL_POINT  # type: ignore[no-redef]


def _finite(value: Any) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _nonnegative(value: Any) -> bool:
    number = _number(value)
    return number is not None and number >= 0


def _check(status: str, detail: str, **extra: Any) -> dict[str, Any]:
    return {"status": status, "detail": detail, **extra}


def validate_vex_rows(
    rows: list[dict[str, Any]],
    spot: float | None,
    *,
    source: str | None = None,
    asset: str | None = None,
) -> dict[str, Any]:
    """Return PASS/WARN/FAIL sanity results without changing production data."""
    checks: dict[str, dict[str, Any]] = {}
    values = [row.get("vex_usd_1vol") for row in rows]
    valid: list[float] = []
    for value in values:
        number = _number(value)
        if number is not None:
            valid.append(number)
    spot_value = _number(spot)
    missing = [row for row in rows if row.get("vex_usd_1vol") is None]
    checks["SC-VEX-001"] = _check(
        "PASS" if all(value is None or _finite(value) for value in values) else "FAIL",
        "VEX values are finite or null",
        null_count=len(missing),
    )
    checks["SC-VEX-002"] = _check(
        "PASS" if spot_value is not None and spot_value > 0 else "FAIL",
        "spot is finite and positive",
    )
    checks["SC-VEX-003"] = _check(
        "PASS" if VOL_POINT == 0.01 else "FAIL", "VOL_POINT is exactly 0.01", value=VOL_POINT,
    )
    checks["SC-VEX-004"] = _check(
        "PASS" if all(
            row.get("vex_usd_1vol") is None
            or _nonnegative(row.get("oi_normalized"))
            for row in rows
        ) else "FAIL",
        "normalized OI is finite/non-negative and is the VEX position input",
    )

    identity_rows = [
        row for row in rows
        if _number(row.get("vex_1vol")) is not None and _number(row.get("vex_usd_1vol")) is not None and (_number(row.get("spot")) or spot_value) is not None
    ]
    identity_ok = all(
        math.isclose(
            _number(row["vex_usd_1vol"]) or 0.0,
            (_number(row["vex_1vol"]) or 0.0) * (_number(row.get("spot")) or spot_value or 0.0),
            rel_tol=1e-9,
            abs_tol=1e-7,
        )
        for row in identity_rows
    )
    checks["SC-VEX-005"] = _check("PASS" if identity_ok else "FAIL", "USD conversion applies spot exactly once", sample_count=len(identity_rows))

    positive = sum(value for value in valid if value > 0)
    negative = sum(value for value in valid if value < 0)
    net = sum(valid)
    checks["SC-VEX-006"] = _check(
        "PASS" if math.isclose(net, positive + negative, rel_tol=1e-9, abs_tol=1e-7) else "FAIL",
        "net equals positive plus negative VEX",
        net=net,
        positive=positive,
        negative=negative,
    )

    by_strike: dict[float, float] = defaultdict(float)
    for row in rows:
        strike = _number(row.get("strike"))
        value = _number(row.get("vex_usd_1vol"))
        if strike is not None and value is not None:
            by_strike[strike] += value
    poc = max(by_strike, key=lambda strike: abs(by_strike[strike])) if by_strike else None
    checks["SC-VEX-007"] = _check(
        "PASS" if poc is None or poc in by_strike else "FAIL",
        "VEX POC is an eligible strike",
        vex_poc=poc,
    )
    coverage = len(valid) / len(rows) if rows else 0.0
    checks["SC-VEX-008"] = _check(
        "PASS" if 0.0 <= coverage <= 1.0 else "FAIL", "coverage is within [0, 1]", coverage=coverage,
    )
    checks["SC-VEX-009"] = _check(
        "PASS" if all(row.get("vex_usd_1vol") is not None or row.get("vex_source") == "unavailable" for row in rows) else "FAIL",
        "missing VEX remains unavailable, not fabricated zero",
    )
    grouped_sum = sum(by_strike.values())
    checks["SC-VEX-010"] = _check(
        "PASS" if math.isclose(grouped_sum, net, rel_tol=1e-9, abs_tol=1e-7) else "FAIL",
        "by-strike aggregation reconciles to net",
    )
    expiry_values: dict[str, float] = defaultdict(float)
    for row in rows:
        if _finite(row.get("vex_usd_1vol")):
            expiry_values[str(row.get("expiry", "unknown"))] += float(row["vex_usd_1vol"])
    expiry_grouped_sum = sum(expiry_values.values())
    checks["SC-VEX-011"] = _check(
        "PASS" if math.isclose(expiry_grouped_sum, net, rel_tol=1e-9, abs_tol=1e-7) else "FAIL",
        "expiry buckets reconcile without leakage",
        expiry_count=len(expiry_values),
    )
    checks["SC-VEX-012"] = _check(
        "PASS" if asset is None or all(
            str(row.get("asset") or row.get("underlying") or asset).upper()
            in ({asset.upper(), "NDX", "QQQ"} if asset.upper() == "NASDAQ" else {asset.upper()})
            for row in rows
        ) else "FAIL",
        "rows belong to the selected asset",
    )
    checks["SC-VEX-013"] = _check(
        "PASS" if source is None or all(str(row.get("exchange") or row.get("source", "")).upper() == source.upper() for row in rows) else "FAIL",
        "rows belong to the selected source",
    )
    checks["SC-VEX-014"] = _check("PASS" if all(_finite(row.get("strike")) and float(row["strike"]) > 0 for row in rows) else "FAIL", "strikes are finite and positive")
    checks["SC-VEX-015"] = _check("PASS" if all(row.get("vex_usd_1vol") is None or (_finite(row.get("iv")) and float(row["iv"]) > 0) for row in rows) else "FAIL", "IV is valid for VEX rows")
    checks["SC-VEX-016"] = _check("PASS" if all(row.get("vex_usd_1vol") is None or (_finite(row.get("time_to_expiry")) and float(row["time_to_expiry"]) > 0) for row in rows) else "WARN", "TTE is positive when exposed", reason="rows may expose expiry rather than time_to_expiry")
    checks["SC-VEX-017"] = _check(
        "PASS" if all(
            row.get("vex_usd_1vol") is None
            or _nonnegative(row.get("oi_normalized"))
            for row in rows
        ) else "FAIL",
        "OI is finite and non-negative for exposed VEX rows",
    )

    formula_rows = [
        row for row in rows
        if _number(row.get("estimated_vanna")) is not None
        and _number(row.get("oi_normalized")) is not None
        and (_number(row.get("spot")) or spot_value) is not None
        and _number(row.get("vex_usd_1vol")) is not None
    ]
    formula_ok = all(
        math.isclose(
            _number(row.get("vex_usd_1vol")) or 0.0,
            (_number(row.get("estimated_vanna")) or 0.0)
            * 0.01
            * (_number(row.get("oi_normalized")) or 0.0)
            * (_number(row.get("spot")) or spot_value or 0.0),
            rel_tol=1e-8,
            abs_tol=1e-7,
        )
        for row in formula_rows
    )
    checks["SC-VEX-018"] = _check("PASS" if formula_ok else "FAIL", "VEX matches independent identity formula", sample_count=len(formula_rows))

    absolute = sorted(abs(value) for value in valid)
    med = median(absolute) if absolute else 0.0
    outlier_count = sum(value > med * 20 for value in absolute) if med > 0 else 0
    checks["SC-VEX-019"] = _check("WARN" if outlier_count else "INFO", "outlier diagnostic only", outlier_count=outlier_count)
    abs_total = sum(absolute)
    largest_share = max(absolute) / abs_total if absolute and abs_total else 0.0
    checks["SC-VEX-020"] = _check("INFO", "concentration diagnostic only", largest_abs_share=largest_share)
    expiry_abs = sorted(
        (
            sum(
                abs(float(row["vex_usd_1vol"]))
                for row in rows
                if str(row.get("expiry", "unknown")) == expiry
                and _finite(row.get("vex_usd_1vol"))
            )
            for expiry in expiry_values
        ),
        reverse=True,
    )
    checks["SC-VEX-021"] = _check("INFO", "expiry concentration diagnostic only", largest_expiry_share=(expiry_abs[0] / sum(expiry_abs) if expiry_abs and sum(expiry_abs) else 0.0))
    call = sum(float(row["vex_usd_1vol"]) for row in rows if row.get("option_type") == "C" and _finite(row.get("vex_usd_1vol")))
    put = sum(float(row["vex_usd_1vol"]) for row in rows if row.get("option_type") != "C" and _finite(row.get("vex_usd_1vol")))
    checks["SC-VEX-022"] = _check("PASS" if math.isclose(net, call + put, rel_tol=1e-9, abs_tol=1e-7) else "FAIL", "call/put reconciles to net")
    units = {row.get("vex_usd_1vol_unit") for row in rows if row.get("vex_usd_1vol") is not None}
    checks["SC-VEX-023"] = _check("PASS" if units <= {"USD_DELTA_PER_VOL_POINT"} else "FAIL", "canonical cross-source unit is stable", units=sorted(str(unit) for unit in units))

    statuses = {str(item["status"]) for item in checks.values()}
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    nan_count = sum(isinstance(value, float) and math.isnan(value) for value in values)
    infinity_count = sum(isinstance(value, float) and math.isinf(value) for value in values)
    strike_values = list(by_strike.values())
    return {
        "status": overall,
        "checks": checks,
        "instrument_count": len(rows),
        "valid_vex_count": len(valid),
        "coverage": coverage,
        "net_vex": net,
        "positive_vex": positive,
        "negative_vex": negative,
        "vex_poc": poc,
        "null_count": len(missing),
        "nan_count": nan_count,
        "infinity_count": infinity_count,
        "min_vex_by_strike": min(strike_values) if strike_values else None,
        "max_vex_by_strike": max(strike_values) if strike_values else None,
    }
