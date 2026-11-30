# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Common, lossless-ish option schema shared by all public exchange adapters."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any


def _number(value: Any) -> float | None:
    if value in (None, "", "null"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class NormalizedOption:
    exchange: str
    instrument: str
    underlying: str
    expiry: str
    strike: float
    option_type: str
    spot: float | None = None
    open_interest: float | None = None
    oi_normalized: float | None = None
    notional_usd: float | None = None
    volume: float | None = None
    mark_price: float | None = None
    iv: float | None = None
    delta: float | None = None
    gamma: float | None = None
    vega: float | None = None
    theta: float | None = None
    vanna: float | None = None
    charm: float | None = None
    vanna_source: str | None = None
    charm_source: str | None = None
    vanna_unit: str | None = None
    charm_unit: str | None = None
    gex: float | None = None
    dex: float | None = None
    timestamp: str | None = None
    source_timestamp: str | None = None
    oi_unit: str | None = None
    contract_multiplier: float | None = None
    settlement_currency: str | None = None
    gex_unit: str | None = None
    dex_unit: str | None = None
    source_provider: str | None = None
    source_feed: str | None = None
    delay_seconds: int | None = None
    underlying_type: str | None = None
    source_underlying: str | None = None
    asset: str | None = None
    source: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def utc_iso(timestamp: Any = None) -> str:
    if timestamp is None:
        return datetime.now(UTC).isoformat()
    if isinstance(timestamp, str):
        try:
            parsed = datetime.fromisoformat(timestamp)
            return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC).isoformat()
        except ValueError:
            pass
    try:
        numeric = float(timestamp)
        if numeric > 10_000_000_000:
            numeric /= 1000
        return datetime.fromtimestamp(numeric, UTC).isoformat()
    except (TypeError, ValueError, OSError, OverflowError):
        return datetime.now(UTC).isoformat()


def normalize_option(exchange: str, instrument: str, underlying: str, expiry: Any,
                     strike: Any, option_type: Any, **fields: Any) -> dict[str, Any]:
    spot = _number(fields.get("spot"))
    oi = _number(fields.get("open_interest", fields.get("oi")))
    multiplier = _number(fields.get("contract_multiplier", fields.get("ct_val")))
    oi_unit = fields.get("oi_unit")
    if oi_unit is None and multiplier is not None:
        oi_unit = "contracts"
    gamma = _number(fields.get("gamma"))
    delta = _number(fields.get("delta"))
    normalized_oi = None
    if oi is not None:
        if multiplier is not None:
            normalized_oi = oi * multiplier
        elif str(oi_unit).lower() in {"btc", "base", "underlying"}:
            normalized_oi = oi
    gex = _number(fields.get("gex"))
    oi_for_exposure = normalized_oi if normalized_oi is not None else oi
    if gex is None and gamma is not None and oi_for_exposure is not None and spot is not None:
        gex = gamma * oi_for_exposure * spot * spot * float(fields.get("move", 0.01))
        if str(option_type).upper() in {"P", "PUT"}:
            gex *= -1
    dex = _number(fields.get("dex"))
    if dex is None and delta is not None and oi_for_exposure is not None and spot is not None:
        dex = delta * oi_for_exposure * spot
    kind = "C" if str(option_type).upper() in {"C", "CALL"} else "P"
    notional_usd = None if normalized_oi is None or spot is None else normalized_oi * spot
    source_key = str(fields.get("source") or exchange).lower()
    source_provider = fields.get("source_provider") or exchange.title()
    asset = str(fields.get("asset") or underlying).upper()
    return NormalizedOption(
        exchange=exchange.upper(), instrument=instrument, underlying=underlying,
        expiry=str(expiry), strike=float(strike), option_type=kind, spot=spot,
        open_interest=oi, oi_normalized=normalized_oi, notional_usd=notional_usd, volume=_number(fields.get("volume")),
        mark_price=_number(fields.get("mark_price")), iv=_number(fields.get("iv")),
        delta=delta, gamma=gamma, vega=_number(fields.get("vega")),
        theta=_number(fields.get("theta")), vanna=_number(fields.get("vanna")),
        charm=_number(fields.get("charm")),
        vanna_source="native" if _number(fields.get("vanna")) is not None else None,
        charm_source="native" if _number(fields.get("charm")) is not None else None,
        vanna_unit="DELTA_PER_VOL" if _number(fields.get("vanna")) is not None else None,
        charm_unit="DELTA_PER_DAY" if _number(fields.get("charm")) is not None else None,
        gex=gex, dex=dex,
        timestamp=utc_iso(fields.get("timestamp")),
        source_timestamp=utc_iso(fields.get("timestamp")) if fields.get("timestamp") is not None else None,
        oi_unit=str(oi_unit) if oi_unit is not None else None,
        contract_multiplier=multiplier, settlement_currency=fields.get("settlement_currency"),
        gex_unit="USD_PER_1PCT" if gex is not None else None,
        dex_unit="USD" if dex is not None else None,
        source_provider=source_provider, source_feed=fields.get("source_feed"),
        delay_seconds=fields.get("delay_seconds"), underlying_type=fields.get("underlying_type"),
        source_underlying=fields.get("source_underlying"),
        asset=asset, source=source_key,
    ).as_dict()
