# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from cache import OptionsCache
from normalization import normalize_option
from server import create_app


def api_row(strike: float, kind: str, expiry: str, exchange: str = "DERIBIT") -> dict:
    return normalize_option(exchange, f"{exchange}-{strike}-{kind}", "BTC", expiry, strike, kind,
                            spot=100, open_interest=10, gamma=0.01, delta=0.2, oi_unit="BTC",
                            contract_multiplier=1, settlement_currency="BTC")


def test_api_exposes_dynamic_cards_and_level_selection():
    expiry = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    rows = [api_row(95, "P", expiry), api_row(100, "C", expiry)]
    cache = OptionsCache({"DERIBIT": lambda: (100, rows)})
    cache.refresh()
    app = create_app(cache, refresh_seconds=60)
    with TestClient(app) as client:
        oi = client.get("/api/snapshot?model=oi&levels=spot,oi_poc").json()
        assert [card["label"] for card in oi["cards"]] == ["Total OI", "OI POC", "Call OI", "Put OI", "Put/Call Ratio"]
        assert set(oi["levels"]) <= {"spot", "oi_poc"}
        assert "series" not in oi["points"][0]
        assert "source_quality" in oi
        assert {card["label"] for card in oi["structure_cards"]} >= {"BTC Spot", "Net GEX", "GEX POC", "Call Wall", "Put Wall", "Total OI"}
        assert oi["viewport"]["mode"] == "auto"
        assert len(client.get("/api/history").json()["snapshots"]) >= 1


def test_api_supports_expiry_breakdown_and_change_mode():
    expiry = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    cache = OptionsCache({"DERIBIT": lambda: (100, [api_row(100, "C", expiry)])})
    cache.refresh(); cache.refresh()
    app = create_app(cache, refresh_seconds=60)
    with TestClient(app) as client:
        response = client.get("/api/snapshot?model=gex&chart_mode=expiry&comparison=change&change_ref=previous")
        data = response.json()
    assert response.status_code == 200
    assert data["chart_mode"] == "expiry"
    assert data["comparison"] == "change"
    assert data["reference_collected_at"] is not None


def test_cache_hydrates_latest_persisted_snapshot(tmp_path):
    snapshot_dir = tmp_path / "snapshots"
    snapshot_dir.mkdir()
    (snapshot_dir / "latest.json").write_text('{"collected_at":"2026-08-07T19:00:00+00:00","rows":[{"exchange":"DERIBIT","strike":100}],"spots":{"DERIBIT":100}}')
    cache = OptionsCache({"DERIBIT": lambda: (None, [])}, snapshot_dir=snapshot_dir)
    snapshot = cache.snapshot()
    assert len(snapshot["rows"]) == 1
    assert snapshot["spots"]["DERIBIT"] == 100
    assert snapshot["status"]["DERIBIT"]["state"] == "STALE"
