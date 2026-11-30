# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from assets import resolve_data_source
from cache import OptionsCache
from charts import export_monitor_html
from exchange_clients import DeribitAdapter
from normalization import normalize_option
from server import create_app

FIXTURE = Path(__file__).parent / "fixtures" / "deribit_assets.json"


class FixtureDeribitClient:
    def __init__(self) -> None:
        self.fixture: dict[str, Any] = json.loads(FIXTURE.read_text())
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def get(self, method: str, params: dict[str, Any] | None = None) -> Any:
        query = params or {}
        self.calls.append((method, query))
        if method == "public/get_currencies":
            return self.fixture["currencies"]
        if method == "public/get_instruments":
            return self.fixture["instruments"].get(query["currency"], [])
        if method == "public/get_book_summary_by_currency":
            instruments = self.fixture["instruments"].get(query["currency"], [])
            return [{"instrument_name": item["instrument_name"], **self.fixture["summaries"][item["instrument_name"]]}
                    for item in instruments]
        if method == "public/ticker":
            name = query["instrument_name"]
            if name.endswith("-PERPETUAL"):
                return {"mark_price": self.fixture["spots"][name.split("-")[0]]}
            return self.fixture["ticks"][name]
        raise AssertionError(f"unexpected method: {method}")


def asset_row(asset: str, strike: float) -> dict[str, Any]:
    return normalize_option("DERIBIT", f"{asset}-{strike}-C", asset, "2030-01-01T00:00:00+00:00",
                            strike, "C", spot=strike, open_interest=10, gamma=0.01, delta=0.5,
                            oi_unit=asset, contract_multiplier=1, settlement_currency=asset)


def test_deribit_discovers_only_currencies_with_active_options_and_collects_generic_assets():
    client = FixtureDeribitClient()
    adapter = DeribitAdapter(client, catalog_ttl=30)

    assets = adapter.get_available_option_assets()
    assert [item["symbol"] for item in assets] == ["BTC", "ETH"]
    spot, rows = adapter.collect("ETH")
    assert spot == 200.0
    assert len(rows) == 2
    assert {row["underlying"] for row in rows} == {"ETH"}
    assert all(row["exchange"] == "DERIBIT" for row in rows)


def test_removed_usdc_is_not_discovered_even_if_deribit_has_active_options():
    client = FixtureDeribitClient()
    client.fixture["currencies"].append({"currency": "USDC"})
    client.fixture["instruments"]["USDC"] = [{
        "instrument_name": "USDC-2030-100-C",
        "is_active": True,
        "expiration_timestamp": 1893456000000,
        "strike": 100,
        "option_type": "call",
    }]
    adapter = DeribitAdapter(client, catalog_ttl=30)

    assert "USDC" not in {item["symbol"] for item in adapter.get_available_option_assets()}
    assert not any(method == "public/get_instruments" and params.get("currency") == "USDC"
                   for method, params in client.calls)


def test_cache_and_api_keep_assets_separate_and_default_to_btc():
    def collect(asset: str) -> tuple[float, list[dict[str, Any]]]:
        return (100.0, [asset_row("BTC", 100)]) if asset == "BTC" else (200.0, [asset_row("ETH", 200)])

    cache = OptionsCache(collect, asset_discovery=lambda: [
        {"symbol": "BTC", "label": "BTC", "option_count": 1},
        {"symbol": "ETH", "label": "ETH", "option_count": 1},
    ])
    cache.refresh("BTC")
    assert cache.default_asset() == "BTC"
    assert cache.snapshot("BTC")["spot"] == 100.0

    app = create_app(cache, refresh_seconds=60)
    with TestClient(app) as http:
        assert [item["symbol"] for item in http.get("/api/assets").json()["assets"]] == ["BTC", "ETH"]
        data = http.get("/api/snapshot?asset=ETH&model=oi").json()
        status = http.get("/api/status?asset=ETH").json()
    assert data["asset"] == "ETH"
    assert data["metrics"]["spot"] == 200.0
    assert {card["label"] for card in data["structure_cards"]} >= {"ETH Spot", "Total OI"}
    assert data["points"]
    assert status["status"]["DERIBIT"]["state"] == "LIVE"
    assert cache.snapshot("ETH")["spot"] == 200.0
    assert all(row["underlying"] == "ETH" for row in cache.history("ETH")[-1]["rows"])
    assert cache.history("BTC")[-1]["rows"][0]["underlying"] != "ETH"


def test_model_filter_does_not_require_unrelated_greeks():
    rows = [{**asset_row("BTC", 100), "gamma": None, "gex": None, "delta": 0.5, "dex": 50.0}]
    cache = OptionsCache(lambda: (100.0, rows))
    cache.refresh()
    app = create_app(cache, refresh_seconds=60)
    with TestClient(app) as http:
        oi = http.get("/api/snapshot?asset=BTC&model=oi").json()
        dex = http.get("/api/snapshot?asset=BTC&model=dex").json()
    assert oi["points"] and oi["metrics"]["total_oi"] == 10.0
    assert dex["points"] and dex["metrics"]["net"] == 50.0


def test_monitor_contains_asset_discovery_and_selection_contract(tmp_path):
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert 'id="asset"' in html
    assert "/api/assets" in html
    assert "p.set('asset'" in html


def test_removed_usdc_snapshots_do_not_rehydrate_or_reappear(tmp_path):
    (tmp_path / "2030-01-01_DERIBIT_USDC.json").write_text(
        '{"asset":"USDC","source":"DERIBIT","collected_at":"2030-01-01T00:00:00+00:00",'
        '"rows":[{"asset":"USDC","exchange":"DERIBIT","strike":1}],"spots":{"DERIBIT":1}}'
    )
    (tmp_path / "2030-01-02_DERIBIT_BTC.json").write_text(
        '{"asset":"BTC","source":"DERIBIT","collected_at":"2030-01-02T00:00:00+00:00",'
        '"rows":[{"asset":"BTC","exchange":"DERIBIT","strike":100}],"spots":{"DERIBIT":100}}'
    )
    cache = OptionsCache(lambda: (None, []), snapshot_dir=tmp_path)

    assert [item["symbol"] for item in cache.available_assets()] == ["BTC"]
    assert cache.snapshot("USDC")["asset"] == "BTC"
    assert cache.history("USDC") == []
    assert resolve_data_source("USDC") == "UNSUPPORTED"
