"""Stable, explicitly-conventioned Vanna and Charm calculations.

The estimator uses spot Black-Scholes because the normalized public schema does
not guarantee a forward price. Native exchange values remain untouched.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

VOL_POINT = 0.01
CALENDAR_DAYS_PER_YEAR = 365.0
CHEX_UNIT = "USD_DELTA_PER_CALENDAR_DAY"
# Native Vanna is not part of either source's documented option Greek set.
# VEX therefore uses the project's estimated Vanna consistently cross-source.
NATIVE_VANNA_SUPPORTED = {"DERIBIT": False, "ALPACA": False}


@dataclass(frozen=True)
class GreekConfig:
    risk_free_rate: float = 0.0
    dividend_yield: float = 0.0
    day_count: float = CALENDAR_DAYS_PER_YEAR
    minimum_tte: float = 1.0 / 3650.0
    model: str = "black_scholes_spot"


def _normal_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def _normal_pdf(value: float) -> float:
    return math.exp(-0.5 * value * value) / math.sqrt(2.0 * math.pi)


def _black_scholes_price(spot: float, strike: float, time_to_expiry: float,
                         volatility: float, option_type: str, config: GreekConfig) -> float:
    sqrt_t = math.sqrt(time_to_expiry)
    carry = config.risk_free_rate - config.dividend_yield
    d1 = (math.log(spot / strike) + (carry + 0.5 * volatility * volatility) * time_to_expiry) / (volatility * sqrt_t)
    d2 = d1 - volatility * sqrt_t
    discount_q = math.exp(-config.dividend_yield * time_to_expiry)
    discount_r = math.exp(-config.risk_free_rate * time_to_expiry)
    if str(option_type).upper().startswith("C"):
        return spot * discount_q * _normal_cdf(d1) - strike * discount_r * _normal_cdf(d2)
    return strike * discount_r * _normal_cdf(-d2) - spot * discount_q * _normal_cdf(-d1)


def implied_volatility(spot: float, strike: float, time_to_expiry: float,
                       option_price: float, option_type: str,
                       config: GreekConfig | None = None) -> float | None:
    """Estimate IV from an option mark using a bounded Black-Scholes solve."""
    cfg = config or GreekConfig()
    if (spot <= 0 or strike <= 0 or time_to_expiry < cfg.minimum_tte
            or option_price <= 0):
        return None
    low, high = 1e-6, 8.0
    intrinsic = max(spot - strike, 0.0) if str(option_type).upper().startswith("C") else max(strike - spot, 0.0)
    if option_price + 1e-8 < intrinsic:
        return None
    if _black_scholes_price(spot, strike, time_to_expiry, high, option_type, cfg) < option_price:
        return None
    for _ in range(80):
        mid = (low + high) / 2
        if _black_scholes_price(spot, strike, time_to_expiry, mid, option_type, cfg) < option_price:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def black_scholes_greeks(
    spot: float,
    strike: float,
    time_to_expiry: float,
    implied_volatility: float,
    option_type: str,
    config: GreekConfig | None = None,
) -> dict[str, float | None]:
    """Return unit Greeks, with Vanna=∂Delta/∂vol and Charm=-∂Delta/∂T.

    Charm is expressed per day (calendar day_count). ``None`` means the
    estimator is not numerically reliable for the supplied inputs.
    """
    cfg = config or GreekConfig()
    if (spot <= 0 or strike <= 0 or time_to_expiry < cfg.minimum_tte
            or implied_volatility <= 0 or cfg.day_count <= 0):
        return {"delta": None, "gamma": None, "vega": None, "vanna": None, "charm": None}
    t = float(time_to_expiry)
    sigma = float(implied_volatility)
    sqrt_t = math.sqrt(t)
    carry = cfg.risk_free_rate - cfg.dividend_yield
    d1 = (math.log(spot / strike) + (carry + 0.5 * sigma * sigma) * t) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    discount_q = math.exp(-cfg.dividend_yield * t)
    pdf = _normal_pdf(d1)
    call = str(option_type).upper().startswith("C")
    delta = discount_q * (_normal_cdf(d1) if call else _normal_cdf(d1) - 1.0)
    gamma = discount_q * pdf / (spot * sigma * sqrt_t)
    vega = spot * discount_q * pdf * sqrt_t
    vanna = -discount_q * pdf * d2 / sigma
    d1_dt = (carry + 0.5 * sigma * sigma) / (sigma * sqrt_t) - d1 / (2.0 * t)
    delta_t = (-cfg.dividend_yield * discount_q * (_normal_cdf(d1) if call else _normal_cdf(d1) - 1.0)
               + discount_q * pdf * d1_dt)
    charm = -delta_t / cfg.day_count
    result = {"delta": delta, "gamma": gamma, "vega": vega, "vanna": vanna, "charm": charm}
    return {key: value if math.isfinite(value) else None for key, value in result.items()}


def calculate_raw_charm_1day(
    spot: float,
    strike: float,
    time_to_expiry: float,
    implied_volatility: float,
    option_type: str,
    config: GreekConfig | None = None,
) -> float | None:
    """Return canonical estimated Charm as Delta change per calendar day."""
    cfg = config or GreekConfig()
    canonical_config = GreekConfig(
        risk_free_rate=cfg.risk_free_rate,
        dividend_yield=cfg.dividend_yield,
        day_count=CALENDAR_DAYS_PER_YEAR,
        minimum_tte=cfg.minimum_tte,
        model=cfg.model,
    )
    value = black_scholes_greeks(
        spot, strike, time_to_expiry, implied_volatility, option_type, canonical_config,
    )["charm"]
    return value if value is None else float(value)


def calculate_charm_position_1day(
    raw_charm_1day: float | None,
    normalized_position_units: float | None,
) -> float | None:
    """Scale canonical Charm by position units without reapplying multiplier."""
    if raw_charm_1day is None or normalized_position_units is None:
        return None
    value = float(raw_charm_1day) * float(normalized_position_units)
    return value if math.isfinite(value) else None


def calculate_chex_usd_1day(
    charm_position_1day: float | None,
    spot: float | None,
) -> float | None:
    """Monetize one calendar day of modeled Charm exposure in USD."""
    if charm_position_1day is None or spot is None or not math.isfinite(float(spot)) or float(spot) <= 0:
        return None
    value = float(charm_position_1day) * float(spot)
    return value if math.isfinite(value) else None


def calculate_vex_1vol(
    raw_vanna: float | None,
    normalized_position_units: float | None,
    vol_point: float = VOL_POINT,
) -> float | None:
    """Return modeled delta-equivalent change for a positive one-vol-point shock.

    ``normalized_position_units`` already includes the instrument multiplier;
    applying it again here would double-count contract size.
    """
    if raw_vanna is None or normalized_position_units is None or vol_point <= 0:
        return None
    value = float(raw_vanna) * float(vol_point) * float(normalized_position_units)
    return value if math.isfinite(value) else None


def calculate_vex_usd_1vol(
    raw_vanna: float | None,
    normalized_position_units: float | None,
    spot: float | None,
    vol_point: float = VOL_POINT,
) -> float | None:
    """Return modeled USD delta-equivalent change for one volatility point."""
    vex_1vol = calculate_vex_1vol(raw_vanna, normalized_position_units, vol_point)
    if vex_1vol is None or spot is None or float(spot) <= 0:
        return None
    value = vex_1vol * float(spot)
    return value if math.isfinite(value) else None


def _expiry_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    text = str(value)
    try:
        parsed = datetime.fromisoformat(text)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    except ValueError:
        for fmt in ("%d%b%y", "%d%b%Y", "%y%m%d"):
            try:
                return datetime.strptime(text.upper(), fmt).replace(tzinfo=UTC)
            except ValueError:
                continue
    return None


def _time_to_expiry(row: dict[str, Any], now: datetime, config: GreekConfig) -> float | None:
    if row.get("time_to_expiry") is not None:
        try:
            return float(row["time_to_expiry"])
        except (TypeError, ValueError):
            return None
    if row.get("dte") is not None:
        try:
            return float(row["dte"]) / config.day_count
        except (TypeError, ValueError):
            return None
    expiry = _expiry_datetime(row.get("expiry"))
    return None if expiry is None else (expiry - now).total_seconds() / (config.day_count * 86400.0)


def enrich_greek_exposures(
    rows: list[dict[str, Any]], spot: float | None, config: GreekConfig | None = None,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Add native/estimated unit Greeks and normalized exposures to rows."""
    cfg = config or GreekConfig()
    current_time = now or datetime.now(UTC)
    enriched: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        native_presence = {model: item.get(model) is not None for model in ("vanna", "charm")}
        oi = item.get("oi_normalized")
        try:
            oi_value = float(oi) if oi is not None else None
        except (TypeError, ValueError):
            oi_value = None
        row_spot = item.get("spot") if item.get("spot") is not None else spot
        time_to_expiry = _time_to_expiry(item, current_time, cfg)
        item["time_to_expiry"] = time_to_expiry
        calculated: dict[str, float | None] = {}
        if row_spot is not None and item.get("iv") is None and item.get("mark_price") is not None and time_to_expiry is not None:
            try:
                estimated_iv = implied_volatility(float(row_spot), float(item["strike"]), time_to_expiry,
                                                  float(item["mark_price"]), str(item.get("option_type", "C")), cfg)
                if estimated_iv is not None:
                    item["iv"] = estimated_iv
            except (TypeError, ValueError, OverflowError):
                pass
        if row_spot is not None and item.get("iv") is not None and time_to_expiry is not None:
            try:
                calculated = black_scholes_greeks(
                    float(row_spot), float(item["strike"]), time_to_expiry,
                    float(item["iv"]), str(item.get("option_type", "C")), cfg,
                )
                for greek in ("delta", "gamma", "vega", "vanna", "charm"):
                    if item.get(greek) is None and calculated.get(greek) is not None:
                        item[greek] = calculated[greek]
            except (TypeError, ValueError, OverflowError):
                calculated = {}
        for model in ("vanna", "charm"):
            value = item.get(model)
            source = "native" if native_presence[model] else ("estimated" if calculated.get(model) is not None else "unavailable")
            item[model] = value
            item[f"{model}_source"] = source
            item[f"{model}_unit"] = "DELTA_PER_VOL" if model == "vanna" else "DELTA_PER_DAY"
            item[f"{model}_exposure"] = value * oi_value if value is not None and oi_value is not None else None
            item[f"{model}_exposure_unit"] = "OI*DELTA_PER_VOL" if model == "vanna" else "OI*DELTA_PER_DAY"
        estimated_vanna = calculated.get("vanna")
        vex_1vol = calculate_vex_1vol(estimated_vanna, oi_value)
        vex_usd_1vol = calculate_vex_usd_1vol(estimated_vanna, oi_value, row_spot)
        raw_charm_1day = calculated.get("charm")
        charm_position_1day = calculate_charm_position_1day(raw_charm_1day, oi_value)
        chex_usd_1day = calculate_chex_usd_1day(charm_position_1day, row_spot)
        item["estimated_vanna"] = estimated_vanna
        item["vex_1vol"] = vex_1vol
        item["vex_usd_1vol"] = vex_usd_1vol
        item["vex_source"] = "estimated" if vex_usd_1vol is not None else "unavailable"
        source_name = str(item.get("exchange") or item.get("source") or "").upper()
        item["native_vanna_for_vex"] = NATIVE_VANNA_SUPPORTED.get(source_name, False)
        item["vex_1vol_unit"] = "UNDERLYING_DELTA_PER_VOL_POINT" if vex_1vol is not None else None
        item["vex_usd_1vol_unit"] = "USD_DELTA_PER_VOL_POINT" if vex_usd_1vol is not None else None
        item["raw_charm_1day"] = raw_charm_1day
        item["charm_position_1day"] = charm_position_1day
        item["chex_usd_1day"] = chex_usd_1day
        item["chex_source"] = "estimated" if chex_usd_1day is not None else "unavailable"
        item["chex_unit"] = CHEX_UNIT if chex_usd_1day is not None else None
        if item.get("spot") is not None and item.get("oi_normalized") is not None:
            if item.get("gex") is None and item.get("gamma") is not None:
                item["gex"] = float(item["gamma"]) * float(item["oi_normalized"]) * float(item["spot"]) ** 2 * 0.01
                if str(item.get("option_type", "C")).upper().startswith("P"):
                    item["gex"] *= -1
                item["gex_unit"] = "USD_PER_1PCT"
            if item.get("dex") is None and item.get("delta") is not None:
                item["dex"] = float(item["delta"]) * float(item["oi_normalized"]) * float(item["spot"])
                item["dex_unit"] = "USD"
        enriched.append(item)
    return enriched
