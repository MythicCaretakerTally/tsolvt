from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from alpaca_client import AlpacaAPIError, AlpacaClient
from assets import ALPACA_ASSETS, resolve_data_source
from cache import OptionsCache
from exchange_clients import AlpacaOptionsAdapter
from normalization import normalize_option
from server import _snapshot_requires_refresh, create_app

FIXTURE = Path(__file__).parent / "fixtures" / "alpaca_options.json"


def test_source_registry_routes_assets_without_removed_exchanges() -> None:
    assert resolve_data_source("BTC") == "DERIBIT"
    assert resolve_data_source("ETH") == "DERIBIT"
    assert resolve_data_source("NASDAQ") == "ALPACA"
    assert resolve_data_source("SPX") == "ALPACA"


def test_selected_asset_refreshes_only_when_snapshot_is_due() -> None:
    now = datetime.now(UTC)
    fresh = {"status": {"ALPACA": {"state": "LIVE", "collected_at": now.isoformat()}}}
    old = {"status": {"ALPACA": {
        "state": "LIVE", "collected_at": (now - timedelta(seconds=30)).isoformat(),
    }}}
    assert not _snapshot_requires_refresh(fresh, "ALPACA", 60)
    assert _snapshot_requires_refresh(old, "ALPACA", 15)
    assert _snapshot_requires_refresh({"status": {"ALPACA": {"state": "IDLE"}}}, "ALPACA", 15)


class FixtureAlpaca:
    configured = True

    def __init__(self, fail: set[str] | None = None) -> None:
        self.fixture: dict[str, Any] = json.loads(FIXTURE.read_text())
        self.fail = fail or set()
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def trading(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        underlying = str(params["underlying_symbols"])
        self.calls.append(("trading", path, params))
        if underlying in self.fail:
            raise AlpacaAPIError(f"fixture failure for {underlying}")
        return {"option_contracts": self.fixture["contracts"].get(underlying, [])}

    def market(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(("market", path, params))
        if path.endswith("indices/latest/values"):
            return {"values": [{"symbol": "SPX", "value": self.fixture["indices"]["SPX"]}]}
        if path.endswith("stocks/snapshots"):
            return {"QQQ": self.fixture["stocks"]["QQQ"]}
        if "/options/snapshots/" in path:
            underlying = path.rsplit("/", 1)[-1]
            if underlying in self.fail:
                raise AlpacaAPIError(f"fixture failure for {underlying}")
            return {"snapshots": self.fixture["snapshots"][underlying]}
        raise AssertionError(f"unexpected market path: {path}")


def test_alpaca_restoration_maps_spx_and_nasdaq_proxy() -> None:
    adapter = AlpacaOptionsAdapter(FixtureAlpaca(), feed="indicative", catalog_ttl=30,
                                   max_expiry_days=2000)

    catalog = adapter.get_available_option_assets()
    assert [item["symbol"] for item in catalog] == ["NASDAQ", "SPX"]
    assert next(item for item in catalog if item["symbol"] == "NASDAQ")["source_underlying"] == "QQQ"

    spx_spot, spx_rows = adapter.collect("SPX")
    ndx_spot, ndx_rows = adapter.collect("NASDAQ")
    assert spx_spot == 5000.0
    assert ndx_spot == 720.0
    assert {row["asset"] for row in spx_rows} == {"SPX"}
    assert {row["underlying"] for row in ndx_rows} == {"NDX"}
    assert all(row["source"] == "alpaca" and row["source_feed"] == "indicative" for row in ndx_rows)
    assert all(row["underlying_type"] == "ETF_PROXY" and row["source_underlying"] == "QQQ" for row in ndx_rows)
    assert all(row["oi_normalized"] is not None and row["gex"] is not None and row["dex"] is not None for row in spx_rows)


def test_nasdaq_proxy_display_name_is_qqq_without_changing_identity() -> None:
    definition = ALPACA_ASSETS["NASDAQ"]
    assert definition.label == "QQQ"
    assert definition.symbol == "NASDAQ"
    assert definition.source == "ALPACA"
    assert definition.source_underlying == "QQQ"


def test_alpaca_one_underlying_failure_does_not_drop_the_other() -> None:
    adapter = AlpacaOptionsAdapter(FixtureAlpaca({"QQQ"}), catalog_ttl=30,
                                   max_expiry_days=2000)
    spot, rows = adapter.collect()
    assert spot == 5000.0
    assert rows and {row["asset"] for row in rows} == {"SPX"}


def test_alpaca_credentials_are_detected_without_secret_exposure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALPACA_API_KEY", "test-public-key")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "test-secret-key")
    client = AlpacaClient()
    representation = repr(client)
    assert client.configured
    assert "test-public-key" not in representation
    assert "test-secret-key" not in representation

    monkeypatch.delenv("ALPACA_API_KEY")
    monkeypatch.delenv("ALPACA_SECRET_KEY")
    monkeypatch.setattr("alpaca_client._local_env", lambda _: None)
    missing = AlpacaClient()
    assert not missing.configured
    with pytest.raises(AlpacaAPIError, match="configure ALPACA_API_KEY"):
        missing.market("v1beta1/indices/latest/values", {})


def _row(source: str, asset: str, strike: float) -> dict[str, Any]:
    underlying = "NDX" if asset == "NASDAQ" else asset
    return normalize_option(source, f"{asset}-{strike}-C", underlying, "2030-01-01", strike, "C",
                            asset=asset, source=source.lower(), spot=strike, open_interest=2,
                            contract_multiplier=100, oi_unit="contracts", delta=0.5, gamma=0.01,
                            settlement_currency="USD")


def test_asset_switch_routes_source_and_isolates_cache_and_api() -> None:
    calls: list[str] = []

    def deribit(asset: str) -> tuple[float, list[dict[str, Any]]]:
        calls.append(f"DERIBIT:{asset}")
        return 100.0, [_row("DERIBIT", asset, 100.0)]

    def alpaca(asset: str) -> tuple[float, list[dict[str, Any]]]:
        calls.append(f"ALPACA:{asset}")
        return 5000.0 if asset == "SPX" else 720.0, [_row("ALPACA", asset, 5000.0 if asset == "SPX" else 720.0)]

    cache = OptionsCache(
        {"DERIBIT": deribit, "ALPACA": alpaca},
        asset_discovery=lambda: [
            {"symbol": "BTC", "source": "DERIBIT"},
            {"symbol": "ETH", "source": "DERIBIT"},
            {"symbol": "NASDAQ", "source": "ALPACA"},
            {"symbol": "SPX", "source": "ALPACA"},
        ],
    )
    app = create_app(cache, refresh_seconds=60)
    with TestClient(app) as http:
        for asset in ("BTC", "NASDAQ", "SPX", "ETH"):
            payload = http.get(f"/api/snapshot?asset={asset}&model=oi").json()
            assert payload["asset"] == asset
            assert payload["source"] == ("ALPACA" if asset in {"NASDAQ", "SPX"} else "DERIBIT")
            assert payload["points"]
            assert payload["metrics"]["total_oi"] > 0
        assets = http.get("/api/assets").json()["assets"]
    assert [item["symbol"] for item in assets] == ["BTC", "ETH", "NASDAQ", "SPX"]
    assert all(call in calls for call in ("DERIBIT:BTC", "ALPACA:NASDAQ", "ALPACA:SPX", "DERIBIT:ETH"))


def test_source_failure_isolated_from_healthy_asset() -> None:
    def deribit(asset: str) -> tuple[float, list[dict[str, Any]]]:
        return 100.0, [_row("DERIBIT", asset, 100.0)]

    def alpaca(_: str) -> tuple[float, list[dict[str, Any]]]:
        raise AlpacaAPIError("Alpaca unavailable")

    cache = OptionsCache(
        {"DERIBIT": deribit, "ALPACA": alpaca},
        asset_discovery=lambda: [
            {"symbol": "BTC", "source": "DERIBIT"},
            {"symbol": "SPX", "source": "ALPACA"},
        ],
    )
    assert cache.refresh("BTC")["status"]["DERIBIT"]["state"] == "LIVE"
    assert cache.refresh("SPX")["status"]["ALPACA"]["state"] == "ERROR"
    assert cache.snapshot("BTC")["rows"]
    assert cache.snapshot("SPX")["rows"] == []
