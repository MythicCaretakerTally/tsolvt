# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from cache import OptionsCache
from config import AUTO_REFRESH_SECONDS
from normalization import normalize_option
from performance import AnalyticsCache
from server import create_app


def _row(asset: str = "BTC") -> dict[str, object]:
    return normalize_option(
        "DERIBIT", f"{asset}-100-C", asset, "2030-01-01", 100, "C",
        spot=100, open_interest=10, gamma=0.01, delta=0.2, gex=10,
        oi_unit="BTC", contract_multiplier=1, settlement_currency=asset,
    )


def test_single_flight_coalesces_concurrent_refreshes() -> None:
    calls = 0
    gate = threading.Event()

    def collect(_: str) -> tuple[float, list[dict[str, object]]]:
        nonlocal calls
        calls += 1
        gate.wait(1)
        return 100.0, [_row()]

    cache = OptionsCache({"DERIBIT": collect}, asset_discovery=lambda: [{"symbol": "BTC", "source": "DERIBIT"}])
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(cache.refresh, "BTC") for _ in range(8)]
        time.sleep(0.02)
        gate.set()
        snapshots = [future.result() for future in futures]
    assert calls == 1
    assert len({snapshot["snapshot_id"] for snapshot in snapshots}) == 1


def test_swr_serves_cached_snapshot_and_revalidates_in_background() -> None:
    calls = 0
    finished = threading.Event()

    def collect(_: str) -> tuple[float, list[dict[str, object]]]:
        nonlocal calls
        calls += 1
        finished.set()
        return 100.0, [_row()]

    cache = OptionsCache({"DERIBIT": collect}, asset_discovery=lambda: [{"symbol": "BTC", "source": "DERIBIT"}])
    first = cache.refresh("BTC")
    old_id = first["snapshot_id"]
    result = cache.request_snapshot("BTC", max_age=AUTO_REFRESH_SECONDS, force_revalidate=True)
    assert result["snapshot_id"] == old_id
    assert result["revalidation"]["state"] in {"IN_FLIGHT", "COALESCED"}
    assert finished.wait(1)
    assert calls == 2


def test_analytics_cache_is_bounded_and_snapshot_aware() -> None:
    cache = AnalyticsCache(max_entries=1)
    first = ("DERIBIT:BTC:1", "gex")
    second = ("DERIBIT:BTC:2", "gex")
    cache.put(first, {"snapshot_id": "1"})
    cache.put(second, {"snapshot_id": "2"})
    assert cache.get(first) is None
    assert cache.get(second) == {"snapshot_id": "2"}


def test_api_reuses_analytics_for_same_snapshot() -> None:
    calls = 0

    def collect(_: str) -> tuple[float, list[dict[str, object]]]:
        nonlocal calls
        calls += 1
        return 100.0, [_row()]

    cache = OptionsCache({"DERIBIT": collect}, asset_discovery=lambda: [{"symbol": "BTC", "source": "DERIBIT"}])
    cache.refresh("BTC")
    app = create_app(cache, refresh_seconds=AUTO_REFRESH_SECONDS)
    with TestClient(app) as client:
        first = client.get("/api/snapshot?asset=BTC&model=gex").json()
        second = client.get("/api/snapshot?asset=BTC&model=gex").json()
    assert calls == 1
    assert first["performance"]["analytics_cache"] == "MISS"
    assert second["performance"]["analytics_cache"] == "HIT"


def test_model_and_filter_switches_do_not_collect_market_data() -> None:
    calls = 0

    def collect(_: str) -> tuple[float, list[dict[str, object]]]:
        nonlocal calls
        calls += 1
        return 100.0, [_row()]

    cache = OptionsCache({"DERIBIT": collect}, asset_discovery=lambda: [{"symbol": "BTC", "source": "DERIBIT"}])
    app = create_app(cache, refresh_seconds=AUTO_REFRESH_SECONDS)
    with TestClient(app) as client:
        for query in (
            "model=gex", "model=oi", "model=dex", "model=vanna", "model=chex", "model=charm",
            "model=gex&expiry=d1", "model=gex&strike_mode=near", "model=gex&levels=spot",
        ):
            response = client.get(f"/api/snapshot?asset=BTC&{query}")
            assert response.status_code == 200
    assert calls == 1


def test_server_enables_gzip_only_for_material_payloads() -> None:
    from fastapi.middleware.gzip import GZipMiddleware

    app = create_app(OptionsCache({}), refresh_seconds=AUTO_REFRESH_SECONDS)
    assert any(m.cls is GZipMiddleware for m in app.user_middleware)


def test_monitor_uses_one_hour_refresh_and_reload_revalidation() -> None:
    from pathlib import Path

    from charts import export_monitor_html

    path = Path("data/monitor.html")
    export_monitor_html(path)
    html = path.read_text()
    assert f"AUTO_REFRESH_SECONDS={AUTO_REFRESH_SECONDS}" in html
    assert "id=\"interval\"" not in html
    assert "15</option>" not in html
    assert "30</option>" not in html
    assert "requestParams.set('refresh','1')" in html
