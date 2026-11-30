# free signals: https://194-242-56-10.sslip.io/m/gh
"""In-memory source+asset snapshot cache with isolated history."""
from __future__ import annotations

import inspect
import json
import re
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Any

try:
    from .assets import canonical_asset as registry_asset
    from .assets import is_removed_asset, merge_asset_catalog, resolve_data_source
    from .greeks import enrich_greek_exposures
except ImportError:
    from assets import canonical_asset as registry_asset  # type: ignore[no-redef]
    from assets import (  # type: ignore[no-redef]
        is_removed_asset,
        merge_asset_catalog,
        resolve_data_source,
    )
    from greeks import enrich_greek_exposures  # type: ignore[no-redef]


Collector = Callable[..., tuple[float | None, list[dict[str, Any]]]]
AssetDiscovery = Callable[[], list[dict[str, Any]]]
SourceResolver = Callable[[str], str]


def _accepts_asset(collector: Collector) -> bool:
    try:
        parameters = inspect.signature(collector).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(parameter.kind in {
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.VAR_POSITIONAL,
    } for parameter in parameters)


class OptionsCache:
    """Keep one isolated snapshot per selected source and option asset.

    The optional discovery callback is deliberately separate from collection so
    changing a UI filter never triggers a new metadata scan.
    """

    def __init__(self, collector: Collector | dict[str, Collector],
                 history_limit: int = 500, snapshot_dir: str | Path | None = None,
                 asset_discovery: AssetDiscovery | None = None,
                 asset_catalog_ttl: float = 300.0,
                 source_resolver: SourceResolver | None = None) -> None:
        self.collectors: dict[str, Collector] = {
            str(key).upper(): value for key, value in collector.items()
        } if isinstance(collector, dict) else {"DERIBIT": collector}
        selected: Collector | None = self.collectors.get("DERIBIT") or next(iter(self.collectors.values()), None)
        self.collector: Collector = selected or (lambda *_args: (None, []))
        self._collector_accepts_asset = _accepts_asset(self.collector)
        self._collector_accepts_asset_by_source = {
            source: _accepts_asset(item) for source, item in self.collectors.items()
        }
        self.source_resolver = source_resolver or resolve_data_source
        self.asset_discovery = asset_discovery
        self.asset_catalog_ttl = max(30.0, asset_catalog_ttl)
        self._lock = Lock()
        self._rows_by_key: dict[str, list[dict[str, Any]]] = {}
        self._spots_by_key: dict[str, float | None] = {}
        self._asset_status: dict[str, dict[str, Any]] = {}
        self._status = {
            source: {"state": "IDLE", "error": None, "collected_at": None, "source": source}
            for source in self.collectors
        }
        self._catalog: list[dict[str, Any]] = []
        self._catalog_at = 0.0
        self._asset_discovery_error: str | None = None
        self._current_asset = "BTC"
        self._rows: list[dict[str, Any]] = []
        self._spots: dict[str, float] = {}
        self.collected_at: str | None = None
        self._history: list[dict[str, Any]] = []
        self._snapshot_ids: dict[str, str] = {}
        self._inflight: dict[str, Future[dict[str, Any]]] = {}
        self._revalidator = ThreadPoolExecutor(max_workers=2, thread_name_prefix="snapshot-revalidate")
        self.history_limit = max(2, history_limit)
        self.snapshot_dir = Path(snapshot_dir) if snapshot_dir else None
        self._loaded_snapshot_paths: set[Path] = set()
        self._history_loaded = False
        self._load_snapshots()

    def _load_snapshots(self, full: bool = False) -> None:
        if not self.snapshot_dir or not self.snapshot_dir.exists():
            return
        paths = sorted(self.snapshot_dir.glob("*.json"))
        if not full:
            latest_by_key: dict[str, Path] = {}
            legacy: list[Path] = []
            for path in paths:
                match = re.search(r"_(DERIBIT|ALPACA)_([A-Z0-9]+)\.json$", path.name)
                if match:
                    latest_by_key[f"{match.group(1)}:{registry_asset(match.group(2))}"] = path
                else:
                    legacy.append(path)
            paths = list(latest_by_key.values()) + (legacy[-1:] if legacy else [])
        else:
            paths = paths[-self.history_limit:]
        for path in sorted(paths):
            if path in self._loaded_snapshot_paths:
                continue
            try:
                item = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if not isinstance(item, dict) or not isinstance(item.get("rows"), list):
                continue
            rows = [row for row in item["rows"] if isinstance(row, dict)]
            raw_sources = [str(row.get("exchange") or row.get("source") or "").upper() for row in rows]
            source = str(item.get("source") or next(
                (candidate for candidate in raw_sources if candidate in {"DERIBIT", "ALPACA"}),
                "DERIBIT",
            )).upper()
            if source not in {"DERIBIT", "ALPACA"}:
                continue
            asset = registry_asset(str(item.get("asset") or next(
                (row.get("asset") or row.get("underlying") for row in rows if row.get("asset") or row.get("underlying")),
                "BTC",
            )))
            if is_removed_asset(asset):
                # Preserve the file for historical/manual recovery, but do not
                # hydrate retired assets into the operational cache.
                continue
            rows = [row for row in rows if str(row.get("exchange") or row.get("source", source)).upper() == source]
            for row in rows:
                row.setdefault("asset", asset)
            snapshot = {
                "asset": asset,
                "source": source,
                "collected_at": item.get("collected_at") or item.get("timestamp_utc"),
                "rows": rows,
                "spots": item.get("spots", {}),
                "snapshot_id": item.get("snapshot_id") or self._snapshot_id(
                    source, asset, str(item.get("collected_at") or "legacy")
                ),
            }
            self._history.append(snapshot)
            self._loaded_snapshot_paths.add(path)
            key = self._key(source, asset)
            self._rows_by_key[key] = list(rows)
            self._snapshot_ids[key] = str(snapshot["snapshot_id"])
            source_spot = snapshot["spots"].get(source) if isinstance(snapshot["spots"], dict) else None
            if source_spot is not None:
                try:
                    self._spots_by_key[key] = float(source_spot)
                except (TypeError, ValueError):
                    pass
        self._history = self._history[-self.history_limit:]
        if self._history:
            latest = self._history[-1]
            self._current_asset = str(latest["asset"]).upper()
            self._rows = list(latest["rows"])
            self._spots = dict(latest.get("spots", {}))
            self.collected_at = latest.get("collected_at")
            stale = {"state": "STALE", "error": "loaded from local snapshot", "collected_at": self.collected_at}
            source = str(latest.get("source") or "DERIBIT").upper()
            self._status = {source: stale}
            self._asset_status[self._key(source, self._current_asset)] = stale
        if full:
            self._history = self._history[-self.history_limit:]
            self._history_loaded = True

    @staticmethod
    def _canonical_asset(value: str | None) -> str:
        return registry_asset(value)

    @staticmethod
    def _key(source: str, asset: str) -> str:
        return f"{str(source).upper()}:{registry_asset(asset)}"

    def _source_for_asset(self, asset: str) -> str:
        candidate = registry_asset(asset)
        for item in self._catalog:
            if self._canonical_asset(str(item.get("symbol"))) == candidate and item.get("source"):
                return str(item["source"]).upper()
        source = str(self.source_resolver(candidate)).upper()
        if source not in self.collectors and len(self.collectors) == 1:
            return next(iter(self.collectors))
        return source

    @staticmethod
    def _snapshot_id(source: str, asset: str, collected_at: str) -> str:
        return f"{str(source).upper()}:{registry_asset(asset)}:{collected_at}"

    def available_assets(self, refresh: bool = False) -> list[dict[str, Any]]:
        """Return the cached source-derived list of option assets."""
        now = time.monotonic()
        if self.asset_discovery and (refresh or not self._catalog or now - self._catalog_at >= self.asset_catalog_ttl):
            try:
                discovered = self.asset_discovery()
                self._catalog = merge_asset_catalog([dict(item) for item in discovered if item.get("symbol")])
                self._asset_discovery_error = None
            except Exception as exc:  # noqa: BLE001
                self._asset_discovery_error = str(exc)
            self._catalog_at = now
        catalog: dict[str, dict[str, Any]] = {
            self._canonical_asset(item.get("symbol")): dict(item)
            for item in self._catalog
            if not is_removed_asset(item.get("symbol"))
        }
        with self._lock:
            known_keys = set(self._rows_by_key)
        for key in known_keys:
            source, asset = key.split(":", 1)
            if is_removed_asset(asset):
                continue
            catalog.setdefault(asset, {"symbol": asset, "label": asset, "source": source,
                                       "option_count": len(self._rows_by_key[key])})
        return [catalog[key] for key in sorted(catalog, key=lambda value: (value != "BTC", value))]

    def default_asset(self) -> str:
        assets = self.available_assets()
        if any(item.get("symbol") == "BTC" for item in assets):
            return "BTC"
        if assets:
            return self._canonical_asset(str(assets[0]["symbol"]))
        with self._lock:
            return self._current_asset or "BTC"

    def resolve_asset(self, requested: str | None = None) -> str:
        candidate = self._canonical_asset(requested or self.default_asset())
        if is_removed_asset(candidate):
            return self.default_asset()
        assets = {self._canonical_asset(str(item["symbol"])) for item in self.available_assets()}
        if assets and candidate not in assets:
            return self.default_asset()
        return candidate

    def _collect(self, asset: str) -> tuple[str, float | None, list[dict[str, Any]]]:
        source = self._source_for_asset(asset)
        collector = self.collectors.get(source, self.collector)
        accepts_asset = self._collector_accepts_asset_by_source.get(source, self._collector_accepts_asset)
        result = collector(asset) if accepts_asset else collector()
        return source, result[0], result[1]

    @staticmethod
    def _collector_metadata(collector: Collector, asset: str) -> dict[str, Any]:
        owner = getattr(collector, "__self__", None)
        method = getattr(owner, "collection_metadata", None)
        if not callable(method):
            return {}
        try:
            value = method(asset)
        except (TypeError, ValueError):
            return {}
        return dict(value) if isinstance(value, dict) else {}

    def _refresh_once(self, asset: str | None = None) -> dict[str, Any]:
        selected_asset = self.resolve_asset(asset)
        source = self._source_for_asset(selected_asset)
        collector = self.collectors.get(source, self.collector)
        try:
            source, spot, rows = self._collect(selected_asset)
            selected_rows: list[dict[str, Any]] = []
            for raw in rows:
                row = dict(raw)
                row_source = str(row.get("exchange") or row.get("source", source)).upper()
                row_asset = self._canonical_asset(str(row.get("asset") or row.get("underlying") or selected_asset))
                if selected_asset == "NASDAQ" and str(row.get("underlying", "")).upper() in {"NDX", "QQQ"}:
                    row_asset = selected_asset
                if row_source == source and row_asset == selected_asset:
                    row.setdefault("asset", selected_asset)
                    selected_rows.append(row)
            rows = selected_rows
            rows = enrich_greek_exposures(rows, spot)
            status: dict[str, Any] = {"state": "LIVE", "error": None, "source": source,
                      "asset": selected_asset, "collected_at": datetime.now(UTC).isoformat(),
                      "collection": self._collector_metadata(collector, selected_asset)}
        except Exception as exc:  # noqa: BLE001
            status = {"state": "ERROR", "error": str(exc), "source": source,
                      "asset": selected_asset, "collected_at": datetime.now(UTC).isoformat(),
                      "collection": self._collector_metadata(collector, selected_asset)}
            with self._lock:
                key = self._key(source, selected_asset)
                spot = self._spots_by_key.get(key)
                rows = list(self._rows_by_key.get(key, []))
        collected_at = datetime.now(UTC).isoformat()
        with self._lock:
            self._current_asset = selected_asset
            key = self._key(source, selected_asset)
            if status["state"] == "LIVE":
                self._rows_by_key[key] = list(rows)
                self._spots_by_key[key] = spot
            self._asset_status[key] = status
            snapshot_id = self._snapshot_id(source, selected_asset, collected_at)
            self._snapshot_ids[key] = snapshot_id
            self._status = {source: status}
            self._rows = list(rows)
            self._spots = {source: float(spot)} if spot is not None else {}
            self.collected_at = collected_at
            history_item = {
                "asset": selected_asset,
                "source": source,
                "collected_at": collected_at,
                "rows": list(rows),
                "spots": dict(self._spots),
                "snapshot_id": snapshot_id,
            }
            if status["state"] == "LIVE":
                self._history.append(history_item)
                self._history = self._history[-self.history_limit:]
            if self.snapshot_dir and status["state"] == "LIVE":
                self.snapshot_dir.mkdir(parents=True, exist_ok=True)
                filename = f"{collected_at.replace(':', '-').replace('+00:00', 'Z')}_{source}_{selected_asset}.json"
                (self.snapshot_dir / filename).write_text(json.dumps(history_item, default=str))
        return self.snapshot(selected_asset)

    def refresh(self, asset: str | None = None) -> dict[str, Any]:
        """Synchronously refresh one asset, coalescing concurrent collectors."""
        selected_asset = self.resolve_asset(asset)
        source = self._source_for_asset(selected_asset)
        key = self._key(source, selected_asset)
        with self._lock:
            future = self._inflight.get(key)
            leader = future is None
            if leader:
                future = Future()
                self._inflight[key] = future
        assert future is not None
        if not leader:
            return future.result()
        try:
            result = self._refresh_once(selected_asset)
            future.set_result(result)
            return result
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock:
                if self._inflight.get(key) is future:
                    del self._inflight[key]

    def revalidate(self, asset: str | None = None) -> bool:
        """Start a background refresh unless one is already in flight."""
        selected_asset = self.resolve_asset(asset)
        source = self._source_for_asset(selected_asset)
        key = self._key(source, selected_asset)
        with self._lock:
            if key in self._inflight:
                return False
        self._revalidator.submit(self.refresh, selected_asset)
        return True

    def request_snapshot(self, asset: str | None = None, max_age: int = 3600,
                         force_revalidate: bool = False,
                         refresh_reason: str | None = None) -> dict[str, Any]:
        """Serve cached data immediately and revalidate stale data in background."""
        selected_asset = self.resolve_asset(asset)
        current = self.snapshot(selected_asset)
        has_data = bool(current.get("rows")) or current.get("spot") is not None
        if not has_data:
            result = self.refresh(selected_asset)
            result["refresh_reason"] = refresh_reason or "cache_miss"
            return result
        status: dict[str, Any] = next(iter(current.get("status", {}).values()), {})
        collected_at = status.get("collected_at") or current.get("collected_at")
        # A persisted snapshot is explicitly marked STALE during hydration.
        # It remains useful for the available models, but must enter SWR so a
        # legacy/pre-VEX snapshot can be replaced by a current capability set.
        stale = status.get("state") in {"IDLE", "ERROR", "STALE"}
        if collected_at:
            try:
                age = (datetime.now(UTC) - datetime.fromisoformat(str(collected_at))).total_seconds()
                stale = stale or age >= max(5, max_age)
            except (TypeError, ValueError):
                stale = True
        if force_revalidate or stale:
            started = self.revalidate(selected_asset)
            current["revalidation"] = {
                "state": "IN_FLIGHT" if started else "COALESCED",
                "reason": refresh_reason or "scheduled_60m",
            }
        return current

    def snapshot(self, asset: str | None = None) -> dict[str, Any]:
        selected_asset = self.resolve_asset(asset)
        source = self._source_for_asset(selected_asset)
        key = self._key(source, selected_asset)
        with self._lock:
            rows = list(self._rows_by_key.get(key, []))
            spot = self._spots_by_key.get(key)
            status = dict(self._asset_status.get(key, {
                "state": "IDLE", "error": None, "source": source, "asset": selected_asset, "collected_at": None,
            }))
            return {
                "asset": selected_asset,
                "source": source,
                "collected_at": status.get("collected_at") or self.collected_at,
                "rows": rows,
                "spot": spot,
                "spots": {source: spot} if spot is not None else {},
                "status": {source: status},
                "snapshot_id": self._snapshot_ids.get(key),
            }

    def history(self, asset: str | None = None) -> list[dict[str, Any]]:
        if self.snapshot_dir and not self._history_loaded:
            self._load_snapshots(full=True)
        selected_asset = self._canonical_asset(asset) if asset else None
        selected_source = self._source_for_asset(selected_asset) if selected_asset else None
        with self._lock:
            items = [item for item in self._history
                     if selected_asset is None or (item.get("asset") == selected_asset and
                                                   str(item.get("source", selected_source)).upper() == selected_source)]
            return [{**item, "rows": list(item["rows"]), "spots": dict(item["spots"])} for item in items]

    def reference(self, minutes: int, asset: str | None = None) -> dict[str, Any] | None:
        target = datetime.now(UTC) - timedelta(minutes=minutes)
        candidates = []
        for item in self.history(asset):
            try:
                timestamp = datetime.fromisoformat(str(item["collected_at"]))
            except (TypeError, ValueError):
                continue
            if timestamp <= target:
                candidates.append((timestamp, item))
        return max(candidates, key=lambda pair: pair[0])[1] if candidates else None
