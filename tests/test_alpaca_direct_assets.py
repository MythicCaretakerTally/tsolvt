# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import time
from typing import Any

from assets import ALPACA_ASSETS, resolve_data_source
from exchange_clients import AlpacaOptionsAdapter

NEW_ASSETS = ("SPY", "IWM", "TLT", "GLD", "NVDA", "IBIT", "TSLA", "AAPL", "META", "AMZN", "MSFT")


def test_new_assets_are_direct_alpaca_registry_definitions() -> None:
    for asset in NEW_ASSETS:
        definition = ALPACA_ASSETS[asset]
        assert resolve_data_source(asset) == "ALPACA"
        assert definition.source == "ALPACA"
        assert definition.source_underlying == asset
        assert definition.underlying_type in {"ETF", "EQUITY"}


class DirectAssetClient:
    configured = True

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def market(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((path, params))
        if path == "v2/stocks/snapshots":
            symbol = str(params["symbols"])
            return {symbol: {"latestTrade": {"p": 150.0, "t": "2030-01-01T12:00:00Z"}}}
        if path == "v1beta1/options/snapshots/NVDA":
            return {"snapshots": {"NVDA300101C00150000": {
                "latestTrade": {"p": 8.0, "t": "2030-01-01T12:00:00Z"},
                "greeks": {"delta": 0.5, "gamma": 0.01},
                "impliedVolatility": 0.25,
            }}}
        raise AssertionError(f"unexpected market path: {path}")


def test_spot_uses_direct_underlying_instead_of_qqq() -> None:
    client = DirectAssetClient()
    adapter = AlpacaOptionsAdapter(client)
    assert adapter._spot("SPY", [], {}) == 150.0
    assert client.calls[0] == ("v2/stocks/snapshots", {"symbols": "SPY", "feed": "iex"})


def test_direct_asset_collection_preserves_underlying_and_asset() -> None:
    client = DirectAssetClient()
    adapter = AlpacaOptionsAdapter(client, max_expiry_days=2000)
    contract = {"symbol": "NVDA300101C00150000", "expiration_date": "2030-01-01",
                "strike_price": "150", "type": "call", "open_interest": "2", "size": "100"}
    adapter._contracts_cache["NVDA"] = (time.monotonic(), [contract])
    spot, rows = adapter.collect("NVDA")
    assert spot == 150.0
    assert rows and rows[0]["asset"] == "NVDA"
    assert rows[0]["underlying"] == "NVDA"
    assert rows[0]["source_underlying"] == "NVDA"
    assert rows[0]["source"] == "alpaca"
