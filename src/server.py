# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""FastAPI service for the Deribit crypto + Alpaca US-market monitor."""
from __future__ import annotations

import math
import threading
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse

try:
    from .analytics import apply_change, build_view, filter_rows
    from .assets import merge_asset_catalog
    from .cache import OptionsCache
    from .charts import export_monitor_html
    from .config import AUTO_REFRESH_SECONDS
    from .performance import AnalyticsCache
except ImportError:
    from analytics import apply_change, build_view, filter_rows  # type: ignore[no-redef]
    from assets import merge_asset_catalog  # type: ignore[no-redef]
    from cache import OptionsCache  # type: ignore[no-redef]
    from charts import export_monitor_html  # type: ignore[no-redef]
    from config import AUTO_REFRESH_SECONDS  # type: ignore[no-redef]
    from performance import AnalyticsCache  # type: ignore[no-redef]

try:
    from .exchange_clients import AlpacaOptionsAdapter, DeribitAdapter
except ImportError:
    from exchange_clients import AlpacaOptionsAdapter, DeribitAdapter  # type: ignore[no-redef]
def _snapshot_requires_refresh(snapshot: dict[str, Any], source: str, interval: int) -> bool:
    status = snapshot.get("status", {}).get(source, {})
    if not status.get("collected_at") or status.get("state") == "IDLE":
        return True
    try:
        age = (datetime.now(UTC) - datetime.fromisoformat(str(status["collected_at"]))).total_seconds()
    except (TypeError, ValueError):
        return True
    return age >= max(5, interval)


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def create_app(cache: OptionsCache | None = None, refresh_seconds: int = AUTO_REFRESH_SECONDS) -> FastAPI:
    if cache is None:
        deribit = DeribitAdapter()
        alpaca = AlpacaOptionsAdapter()

        def discover_assets() -> list[dict[str, Any]]:
            deribit_assets = deribit.get_available_option_assets()
            alpaca_assets = alpaca.get_available_option_assets()
            return merge_asset_catalog(deribit_assets, alpaca_assets)

        cache = OptionsCache({"DERIBIT": deribit.collect, "ALPACA": alpaca.collect},
                             asset_discovery=discover_assets, snapshot_dir="data/snapshots")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        def loop() -> None:
            while True:
                cache.request_snapshot(max_age=app.state.refresh_seconds)
                time.sleep(max(5, refresh_seconds))

        threading.Thread(target=loop, daemon=True, name="deribit-refresh").start()
        yield

    app = FastAPI(title="GEX Options Monitor", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.cache = cache
    app.state.refresh_seconds = max(5, refresh_seconds)
    app.state.analytics_cache = AnalyticsCache()
    app.state.monitor_path = Path(__file__).resolve().parent.parent / "data" / "monitor.html"

    @app.get("/")
    def monitor() -> FileResponse:
        path = app.state.monitor_path
        if not path.exists():
            export_monitor_html(path)
        return FileResponse(path)

    @app.get("/api/assets")
    def assets() -> dict[str, Any]:
        available = cache.available_assets()
        return {"assets": available, "default_asset": cache.default_asset(),
                "sources": sorted({str(item.get("source", "DERIBIT")).upper() for item in available})}

    @app.get("/api/status")
    def status(asset: str | None = Query(None)) -> dict[str, Any]:
        selected_asset = cache.resolve_asset(asset)
        snap = cache.snapshot(selected_asset)
        source = str(snap.get("source", "DERIBIT")).upper()
        return {"asset": selected_asset, "assets": cache.available_assets(), "collected_at": snap["collected_at"],
                "source": source, "status": snap["status"], "instruments": len(snap["rows"]),
                "spot": snap.get("spot")}

    @app.get("/api/history")
    def history(limit: int = Query(100, ge=1, le=500), asset: str | None = Query(None)) -> dict[str, Any]:
        return {"snapshots": cache.history(cache.resolve_asset(asset))[-limit:]}

    @app.get("/api/snapshot")
    def snapshot(model: str = Query("gex"), expiry: str = Query("all"), strike_mode: str = Query("all"),
                 range_pct: float = Query(10), strike_min: float | None = Query(None),
                 strike_max: float | None = Query(None), single_strike: float | None = Query(None),
                 chart_mode: str = Query("profile"), comparison: str = Query("absolute"),
                 change_ref: str = Query("previous"), material_threshold: float = Query(0.05),
                 levels: str = Query("all"), viewport_mode: str = Query("auto"),
                 viewport_near_pct: float = Query(10), asset: str = Query("BTC"),
                 refresh: bool = Query(False)) -> dict[str, Any]:
        selected_asset = cache.resolve_asset(asset)
        snap = cache.request_snapshot(
            selected_asset,
            app.state.refresh_seconds,
            force_revalidate=refresh,
            refresh_reason="page_reload" if refresh else "scheduled_60m",
        )
        source = str(snap.get("source", "DERIBIT")).upper()
        if _snapshot_requires_refresh(snap, source, app.state.refresh_seconds) and not snap.get("revalidation"):
            snap = cache.refresh(selected_asset)
            source = str(snap.get("source", source)).upper()
        spot_values = [float(row["spot"]) for row in snap["rows"] if row.get("spot") is not None]
        spot = snap.get("spot") or (sum(spot_values) / len(spot_values) if spot_values else None)
        rows = filter_rows(snap["rows"], expiry, strike_mode, range_pct, strike_min, strike_max,
                           single_strike, spot, material_threshold, model, selected_asset)
        reference = None
        if comparison == "change":
            asset_history = cache.history(selected_asset)
            reference = asset_history[-2] if change_ref == "previous" and len(asset_history) > 1 else cache.reference({"15m": 15, "1h": 60}.get(change_ref, 15), selected_asset)
            if reference is not None:
                reference_rows = filter_rows(reference["rows"], expiry, strike_mode, range_pct, strike_min, strike_max,
                                             single_strike, spot, material_threshold, model, selected_asset)
                rows = apply_change(rows, reference_rows, model)
        reference_collected_at = reference.get("collected_at") if reference else None
        analytics_key = (snap.get("snapshot_id"), selected_asset, model, expiry, strike_mode,
                         float(range_pct), strike_min, strike_max, single_strike,
                         float(material_threshold), chart_mode, comparison, change_ref,
                         reference_collected_at, viewport_mode, float(viewport_near_pct))
        cached_view = app.state.analytics_cache.get(analytics_key)
        analytics_cache_hit = cached_view is not None
        if cached_view is None:
            built_view = build_view(rows, spot, model, chart_mode=chart_mode, comparison=comparison,
                                    viewport_mode=viewport_mode, viewport_near_pct=viewport_near_pct,
                                    material_threshold=material_threshold, asset=selected_asset)
            app.state.analytics_cache.put(analytics_key, built_view)
            view = {**built_view, "levels": dict(built_view.get("levels", {}))}
        else:
            view = {**cached_view, "levels": dict(cached_view.get("levels", {}))}
        view["levels"]["spot"] = spot
        if levels != "all":
            allowed = {item.strip() for item in levels.split(",")}
            if "call_wall" in allowed:
                allowed.update({"call_wall_l1", "call_wall_l2"})
            if "put_wall" in allowed:
                allowed.update({"put_wall_l1", "put_wall_l2"})
            view["levels"] = {key: value for key, value in view["levels"].items() if key in allowed}
        missing_delta = sum(row.get("delta") is None for row in rows)
        missing_gamma = sum(row.get("gamma") is None for row in rows)
        source_timestamps = [str(row["source_timestamp"]) for row in rows if row.get("source_timestamp")]
        source_timestamp = max(source_timestamps) if source_timestamps else None
        expected_delay_seconds = max((int(row.get("delay_seconds") or 0) for row in rows), default=0)
        age_seconds = None
        if source_timestamp:
            try:
                age_seconds = max(0.0, (datetime.now(UTC) - datetime.fromisoformat(source_timestamp)).total_seconds())
            except ValueError:
                pass
        status = snap["status"].get(source, {"state": "IDLE", "error": None, "collected_at": None})
        state = status["state"]
        stale_after_seconds = app.state.refresh_seconds * 3 + expected_delay_seconds
        if state == "LIVE" and age_seconds is not None and age_seconds > stale_after_seconds:
            state = "STALE"
        vex_values = [row.get("vex_usd_1vol") for row in rows]
        vex_valid_count = sum(_finite_number(value) for value in vex_values)
        model_fields = {"gex": "gex", "oi": "oi_normalized", "dex": "dex",
                        "vanna": "vex_usd_1vol", "chex": "chex_usd_1day", "charm": "charm_exposure"}
        quality = {**status, "state": state, "instruments": len(rows), "source_timestamp": source_timestamp,
                   "snapshot_age_seconds": age_seconds,
                   "expected_delay_seconds": expected_delay_seconds,
                   "source_feed": next((row.get("source_feed") for row in rows if row.get("source_feed")), None),
                   "missing_delta_pct": missing_delta / len(rows) if rows else None,
                   "missing_gamma_pct": missing_gamma / len(rows) if rows else None,
                   "available_models": [candidate for candidate, field in model_fields.items()
                                        if any(_finite_number(row.get(field)) or
                                               (candidate == "oi" and _finite_number(row.get("open_interest")))
                                               for row in rows)],
                   "vex_available": vex_valid_count > 0,
                   "vex_valid_count": vex_valid_count,
                   "vex_total_count": len(rows),
                   "vex_unavailable_reason": None if vex_valid_count > 0 else "NO_VEX_DATA",
                   "chex_available": any(_finite_number(row.get("chex_usd_1day")) for row in rows),
                   "chex_valid_count": sum(_finite_number(row.get("chex_usd_1day")) for row in rows),
                   "chex_unavailable_reason": None if any(_finite_number(row.get("chex_usd_1day")) for row in rows) else "NO_CHEX_DATA"}
        snapshot_age = None
        if snap["collected_at"]:
            try:
                snapshot_age = (datetime.now(UTC) - datetime.fromisoformat(str(snap["collected_at"]))).total_seconds()
            except ValueError:
                snapshot_age = None
        stale = state == "STALE" or (snapshot_age is not None and snapshot_age > stale_after_seconds)
        collection = status.get("collection") if isinstance(status, dict) else None
        collection_partial = isinstance(collection, dict) and collection.get("collection_complete") is False
        quality_label = "ERROR" if state == "ERROR" else ("PARTIAL" if missing_delta or missing_gamma or collection_partial else ("STALE" if stale else "GOOD"))
        available_assets = cache.available_assets()
        asset_meta = next((item for item in available_assets if str(item.get("symbol", "")).upper() == selected_asset), {})
        view.update({"asset": selected_asset, "source": source, "assets": available_assets,
                     "asset_meta": asset_meta, "collected_at": snap["collected_at"],
                     "status": {source: {**status, "state": state}},
                     "source_quality": quality, "reference_collected_at": reference.get("collected_at") if reference else None,
                     "data_quality": {"label": quality_label, "missing_greeks": missing_delta, "stale": stale},
                     "compatibility": {"compatible": True, "reason": None}})
        view["performance"] = {"snapshot_id": snap.get("snapshot_id"),
                                "analytics_cache": "HIT" if analytics_cache_hit else "MISS",
                                "revalidation": snap.get("revalidation"),
                                "refresh_reason": snap.get("refresh_reason")}
        return view

    app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
    return app


app = create_app()
