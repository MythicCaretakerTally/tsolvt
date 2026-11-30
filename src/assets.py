"""Central asset registry and source routing."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AssetDefinition:
    symbol: str
    label: str
    source: str
    market: str
    source_underlying: str
    underlying_type: str
    settlement_currency: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "label": self.label,
            "source": self.source,
            "market": self.market,
            "source_underlying": self.source_underlying,
            "underlying_type": self.underlying_type,
            "settlement_currency": self.settlement_currency,
        }


ALPACA_ASSETS: dict[str, AssetDefinition] = {
    "NASDAQ": AssetDefinition("NASDAQ", "QQQ", "ALPACA", "us", "QQQ", "ETF_PROXY", "USD"),
    "SPX": AssetDefinition("SPX", "SPX", "ALPACA", "us", "SPX", "INDEX", "USD"),
    "SPY": AssetDefinition("SPY", "SPY", "ALPACA", "us", "SPY", "ETF", "USD"),
    "IWM": AssetDefinition("IWM", "IWM", "ALPACA", "us", "IWM", "ETF", "USD"),
    "TLT": AssetDefinition("TLT", "TLT", "ALPACA", "us", "TLT", "ETF", "USD"),
    "GLD": AssetDefinition("GLD", "GLD", "ALPACA", "us", "GLD", "ETF", "USD"),
    "NVDA": AssetDefinition("NVDA", "NVDA", "ALPACA", "us", "NVDA", "EQUITY", "USD"),
    "IBIT": AssetDefinition("IBIT", "IBIT", "ALPACA", "us", "IBIT", "ETF", "USD"),
    "TSLA": AssetDefinition("TSLA", "TSLA", "ALPACA", "us", "TSLA", "EQUITY", "USD"),
    "AAPL": AssetDefinition("AAPL", "AAPL", "ALPACA", "us", "AAPL", "EQUITY", "USD"),
    "META": AssetDefinition("META", "META", "ALPACA", "us", "META", "EQUITY", "USD"),
    "AMZN": AssetDefinition("AMZN", "AMZN", "ALPACA", "us", "AMZN", "EQUITY", "USD"),
    "MSFT": AssetDefinition("MSFT", "MSFT", "ALPACA", "us", "MSFT", "EQUITY", "USD"),
}

# Kept as an explicit compatibility boundary so legacy snapshots can remain on
# disk without making a retired asset operational again.
REMOVED_ASSETS = frozenset({"USDC"})


def canonical_asset(value: str | None) -> str:
    """Return the public asset symbol used by the monitor."""
    symbol = str(value or "BTC").strip().upper()
    return "NASDAQ" if symbol in {"NDX", "QQQ"} else symbol


def is_removed_asset(value: str | None) -> bool:
    return canonical_asset(value) in REMOVED_ASSETS


def resolve_data_source(asset: str | None) -> str:
    """Resolve the source responsible for an asset."""
    symbol = canonical_asset(asset)
    if symbol in REMOVED_ASSETS:
        return "UNSUPPORTED"
    return "ALPACA" if symbol in ALPACA_ASSETS else "DERIBIT"


def asset_definition(asset: str | None) -> AssetDefinition | None:
    return ALPACA_ASSETS.get(canonical_asset(asset))


def merge_asset_catalog(*catalogs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge source-derived catalog entries without duplicate symbols."""
    merged: dict[str, dict[str, Any]] = {}
    for catalog in catalogs:
        for item in catalog:
            symbol = canonical_asset(str(item.get("symbol") or ""))
            if not symbol or is_removed_asset(symbol):
                continue
            current = dict(item)
            current["symbol"] = symbol
            definition = asset_definition(symbol)
            if definition is not None:
                current = {**definition.as_dict(), **current}
            current["source"] = str(current.get("source") or "DERIBIT").upper()
            merged[symbol] = current
    return [merged[key] for key in sorted(merged, key=lambda value: (value != "BTC", value))]
