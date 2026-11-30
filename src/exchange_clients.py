# free signals: https://194-242-56-10.sslip.io/m/gh
"""Source adapters for Deribit crypto and Alpaca US-market options."""
from __future__ import annotations

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

try:
    from .alpaca_client import AlpacaAPIError, AlpacaClient
    from .assets import ALPACA_ASSETS, asset_definition, canonical_asset, is_removed_asset
    from .deribit_client import DeribitAPIError, DeribitClient
    from .normalization import normalize_option, utc_iso
except ImportError:
    from alpaca_client import AlpacaAPIError, AlpacaClient  # type: ignore[no-redef]
    from assets import (  # type: ignore[no-redef]
        ALPACA_ASSETS,
        asset_definition,
        canonical_asset,
        is_removed_asset,
    )
    from deribit_client import DeribitAPIError, DeribitClient  # type: ignore[no-redef]
    from normalization import normalize_option, utc_iso  # type: ignore[no-redef]


ALPACA_MAX_CONTRACT_PAGES = 1_000
ALPACA_CONTRACT_PAGE_SIZE = 10_000
ALPACA_OPTIONS_BATCH_SIZE = 100
ALPACA_SNAPSHOT_RETRIES = 2


class DeribitAdapter:
    exchange = "DERIBIT"

    def __init__(self, client: DeribitClient | None = None, catalog_ttl: float = 300.0) -> None:
        self.client = client or DeribitClient()
        self.catalog_ttl = max(30.0, catalog_ttl)
        self._catalog: list[dict[str, Any]] | None = None
        self._catalog_at = 0.0
        self._instruments: dict[str, tuple[float, list[dict[str, Any]]]] = {}

    def _option_instruments(self, currency: str) -> list[dict[str, Any]]:
        key = currency.upper()
        cached = self._instruments.get(key)
        if cached and time.monotonic() - cached[0] < self.catalog_ttl:
            return list(cached[1])
        # Deribit expects lowercase JSON booleans in query parameters; omitting
        # this optional flag uses the public endpoint's non-expired default.
        result = self.client.get("public/get_instruments", {"currency": key, "kind": "option"})
        if isinstance(result, dict):
            result = result.get("instruments", result.get("result", []))
        if not isinstance(result, list):
            result = []
        instruments = [item for item in result if isinstance(item, dict) and item.get("is_active", True)]
        self._instruments[key] = (time.monotonic(), instruments)
        return list(instruments)

    def get_available_option_assets(self, refresh: bool = False) -> list[dict[str, Any]]:
        """Discover currencies that currently have active Deribit options."""
        if not refresh and self._catalog is not None and time.monotonic() - self._catalog_at < self.catalog_ttl:
            return [dict(item) for item in self._catalog if not is_removed_asset(item.get("symbol"))]
        try:
            raw_currencies = self.client.get("public/get_currencies")
        except DeribitAPIError:
            raw_currencies = []
        if isinstance(raw_currencies, dict):
            raw_currencies = raw_currencies.get("currencies", raw_currencies.get("result", []))
        if not isinstance(raw_currencies, list):
            raw_currencies = []
        candidates = {
            str(item.get("currency") or item.get("coin") or item.get("symbol")).upper()
            for item in raw_currencies if isinstance(item, dict)
        }
        candidates.discard("NONE")
        candidates.difference_update({asset for asset in candidates if is_removed_asset(asset)})
        candidates.add("BTC")
        assets: list[dict[str, Any]] = []
        for currency in sorted(candidates, key=lambda value: (value != "BTC", value)):
            try:
                instruments = self._option_instruments(currency)
            except DeribitAPIError:
                continue
            if not instruments:
                continue
            expiries = sorted({
                utc_iso(item["expiration_timestamp"])
                for item in instruments
                if item.get("expiration_timestamp") is not None
            })
            assets.append({
                "symbol": currency,
                "label": currency,
                "option_count": len(instruments),
                "expiries": expiries,
            })
        self._catalog = assets
        self._catalog_at = time.monotonic()
        return [dict(item) for item in assets]

    def _spot(self, currency: str) -> float | None:
        perpetual = f"{currency.upper()}-PERPETUAL"
        try:
            ticker = self.client.get("public/ticker", {"instrument_name": perpetual})
            value = ticker.get("mark_price") or ticker.get("index_price")
            return float(value) if value is not None else None
        except (DeribitAPIError, TypeError, ValueError):
            pass
        try:
            ticker = self.client.get("public/get_index_price", {"index_name": f"{currency.lower()}_usd"})
            value = ticker.get("index_price") if isinstance(ticker, dict) else None
            return float(value) if value is not None else None
        except (DeribitAPIError, TypeError, ValueError):
            return None

    def _option_ticker(self, instrument: str) -> dict[str, Any]:
        try:
            result = self.client.get("public/ticker", {"instrument_name": instrument})
            return result if isinstance(result, dict) else {}
        except DeribitAPIError:
            return {}

    def collect(self, asset: str = "BTC") -> tuple[float | None, list[dict[str, Any]]]:
        currency = asset.upper().strip()
        if is_removed_asset(currency):
            raise ValueError(f"unsupported removed asset: {currency}")
        spot = self._spot(currency)
        instruments = self._option_instruments(currency)
        summaries = self.client.get("public/get_book_summary_by_currency", {"currency": currency, "kind": "option"})
        summary_by_name = {str(item.get("instrument_name")): item for item in summaries}
        rows: list[dict[str, Any]] = []
        names = [str(instrument.get("instrument_name", "")) for instrument in instruments]
        with ThreadPoolExecutor(max_workers=min(8, max(1, len(names))), thread_name_prefix="deribit-ticker") as pool:
            tickers = list(pool.map(self._option_ticker, names))
        for instrument, tick in zip(instruments, tickers):
            name = str(instrument.get("instrument_name", ""))
            match = re.match(r"^(?P<underlying>[A-Z0-9]+)-(?P<expiry>\d{1,2}[A-Z]{3}\d{2})-(?P<strike>\d+(?:\.\d+)?)-(?P<type>[CP])$", name)
            if not match:
                continue
            summary = summary_by_name.get(name, {})
            greeks = tick.get("greeks") or {}
            expiration = instrument.get("expiration_timestamp")
            expiry = utc_iso(expiration) if expiration is not None else match.group("expiry")
            mark_price = tick.get("mark_price", summary.get("mark_price"))
            mark_iv = tick.get("mark_iv", summary.get("mark_iv"))
            timestamp = tick.get("timestamp", summary.get("timestamp"))
            rows.append(normalize_option(
                self.exchange, name, currency, expiry, match.group("strike"), match.group("type"), spot=spot,
                open_interest=summary.get("open_interest"), volume=summary.get("volume"),
                mark_price=mark_price, iv=mark_iv, timestamp=timestamp,
                oi_unit=currency, contract_multiplier=1, settlement_currency=currency, **greeks,
            ))
        return spot, rows


def _number(value: Any) -> float | None:
    if value in (None, "", "null"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class AlpacaOptionsAdapter:
    """Collect normalized option rows for SPX and the historical QQQ proxy."""

    exchange = "ALPACA"
    source = "alpaca"
    feed = "indicative"

    def __init__(self, client: AlpacaClient | Any | None = None, feed: str | None = None,
                 catalog_ttl: float = 300.0, max_expiry_days: int | None = None,
                 max_contracts: int | None = None) -> None:
        self.client = client or AlpacaClient()
        self.feed = (feed or os.getenv("ALPACA_OPTIONS_FEED") or self.feed).lower()
        self.catalog_ttl = max(30.0, catalog_ttl)
        self.max_expiry_days = max_expiry_days or int(os.getenv("ALPACA_MAX_EXPIRY_DAYS", "90"))
        # Zero means no configured universe cap; pagination is the completeness
        # mechanism. A positive value is an explicit operator safety limit.
        configured_max = int(os.getenv("ALPACA_MAX_CONTRACTS", "0"))
        self.max_contracts = max_contracts if max_contracts is not None else configured_max
        self.batch_size = max(1, int(os.getenv("ALPACA_OPTIONS_BATCH_SIZE", str(ALPACA_OPTIONS_BATCH_SIZE))))
        self.snapshot_retries = max(0, int(os.getenv("ALPACA_SNAPSHOT_RETRIES", str(ALPACA_SNAPSHOT_RETRIES))))
        self._contracts_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}
        self._contract_metadata: dict[str, dict[str, Any]] = {}
        self._snapshot_metadata: dict[str, dict[str, Any]] = {}
        self._catalog: list[dict[str, Any]] | None = None
        self._catalog_at = 0.0
        self._errors: dict[str, str | None] = {}

    @staticmethod
    def _asset(value: str | None) -> str:
        symbol = canonical_asset(value)
        if symbol not in ALPACA_ASSETS:
            raise AlpacaAPIError(f"ALPACA: unsupported option asset {symbol}")
        return symbol

    @staticmethod
    def _items(payload: dict[str, Any], key: str) -> list[dict[str, Any]]:
        value = payload.get(key, payload.get("data", []))
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def _contracts(self, source_underlying: str, refresh: bool = False) -> list[dict[str, Any]]:
        cached = self._contracts_cache.get(source_underlying)
        if cached and not refresh and time.monotonic() - cached[0] < self.catalog_ttl:
            return list(cached[1])
        today = datetime.now(UTC).date()
        params: dict[str, Any] = {
            "underlying_symbols": source_underlying,
            "status": "active",
            "expiration_date_gte": today.isoformat(),
            "expiration_date_lte": (today + timedelta(days=self.max_expiry_days)).isoformat(),
            "limit": ALPACA_CONTRACT_PAGE_SIZE,
        }
        contracts: list[dict[str, Any]] = []
        unique: dict[str, dict[str, Any]] = {}
        token: str | None = None
        page_count = 0
        seen_tokens: set[str] = set()
        collection_complete = False
        truncated_by_config = False
        query = dict(params)
        while True:
            if page_count >= ALPACA_MAX_CONTRACT_PAGES:
                break
            query = dict(params)
            if token:
                query["page_token"] = token
            payload = self.client.trading("v2/options/contracts", query)
            page_count += 1
            page_items = self._items(payload, "option_contracts")
            for item in page_items:
                key = str(item.get("symbol") or item.get("id") or "")
                if key:
                    unique[key] = item
            next_token = payload.get("next_page_token")
            if not next_token:
                collection_complete = True
                break
            next_value = str(next_token)
            if next_value in seen_tokens or next_value == str(token):
                break
            seen_tokens.add(next_value)
            token = next_value
            if self.max_contracts > 0 and len(unique) >= self.max_contracts:
                truncated_by_config = True
                break
        contracts = list(unique.values())
        if self.max_contracts > 0:
            contracts = contracts[:self.max_contracts]
        today = datetime.now(UTC).date()
        last_day = today + timedelta(days=self.max_expiry_days)
        result = []
        for item in contracts:
            if not item.get("symbol") and not item.get("id"):
                continue
            if str(item.get("status", "active")).lower() not in {"active", ""}:
                continue
            expiry = str(item.get("expiration_date") or "")
            if expiry:
                try:
                    expiry_date = datetime.fromisoformat(expiry).date()
                except ValueError:
                    expiry_date = None
                if expiry_date is not None and not today <= expiry_date <= last_day:
                    continue
            result.append(item)
        result.sort(key=lambda item: (
            str(item.get("expiration_date") or ""),
            _number(item.get("strike_price")) or 0.0,
            str(item.get("type") or ""),
            str(item.get("symbol") or item.get("id") or ""),
        ))
        self._contract_metadata[source_underlying] = {
            "contracts_discovered": len(contracts),
            "contracts_unique": len(unique),
            "contracts_filtered": len(result),
            "expected_for_market_data": len(result),
            "contracts_after_status_filter": len(contracts),
            "contracts_after_expiry_filter": len(result),
            "page_count": page_count,
            "collection_complete": collection_complete and not truncated_by_config and page_count < ALPACA_MAX_CONTRACT_PAGES,
            "truncated_by_config": truncated_by_config,
            "max_contracts": self.max_contracts or None,
        }
        self._contracts_cache[source_underlying] = (time.monotonic(), result)
        return list(result)

    @staticmethod
    def _snapshot_map(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
        value = payload.get("snapshots", payload.get("data", payload))
        if isinstance(value, dict):
            return {str(key): item for key, item in value.items() if isinstance(item, dict)}
        if isinstance(value, list):
            return {str(item.get("symbol") or item.get("S")): item for item in value if isinstance(item, dict)}
        return {}

    def _snapshots(self, source_underlying: str, symbols: list[str]) -> dict[str, dict[str, Any]]:
        if not symbols:
            return {}
        params = {"feed": self.feed, "limit": 1000,
                  "expiration_date_gte": datetime.now(UTC).date().isoformat()}
        requested = set(symbols)
        page_count = 0
        batch_count = 0
        failed_batches = 0
        retry_count = 0
        partial_responses = 0
        batch_diagnostics: list[dict[str, Any]] = []
        bulk_error: str | None = None
        try:
            result: dict[str, dict[str, Any]] = {}
            token: str | None = None
            seen_tokens: set[str] = set()
            while True:
                query = dict(params)
                if token:
                    query["page_token"] = token
                payload = self.client.market(f"v1beta1/options/snapshots/{source_underlying}", query)
                page_count += 1
                result.update({key: value for key, value in self._snapshot_map(payload).items() if key in requested})
                next_token = payload.get("next_page_token") or payload.get("page_token")
                if not next_token or len(result) >= len(requested):
                    break
                next_value = str(next_token)
                if next_value in seen_tokens or next_value == str(token):
                    break
                seen_tokens.add(next_value)
                token = next_value
        except AlpacaAPIError as exc:
            # Keep pages already received; the symbol-batch fallback can fill
            # only the missing contracts without discarding valid data.
            bulk_error = type(exc).__name__

        missing = [symbol for symbol in symbols if symbol not in result]
        fallback_result: dict[str, dict[str, Any]] = dict(result)
        for start in range(0, len(missing), self.batch_size):
            batch = missing[start:start + self.batch_size]
            batch_count += 1
            requested = set(batch)
            batch_result: dict[str, dict[str, Any]] = {}
            attempts = 0
            batch_error: str | None = None
            started = time.perf_counter()
            while requested and attempts <= self.snapshot_retries:
                query = {"symbols": ",".join(sorted(requested)), "feed": self.feed, "limit": len(requested)}
                try:
                    payload = self.client.market("v1beta1/options/snapshots", query)
                except AlpacaAPIError as exc:
                    batch_error = type(exc).__name__
                    if attempts >= self.snapshot_retries:
                        break
                    attempts += 1
                    retry_count += 1
                    continue
                returned = {key: value for key, value in self._snapshot_map(payload).items() if key in requested}
                batch_result.update(returned)
                requested -= set(returned)
                if requested and attempts < self.snapshot_retries:
                    attempts += 1
                    retry_count += 1
                    partial_responses += 1
                else:
                    break
            fallback_result.update(batch_result)
            if requested:
                failed_batches += 1
            if batch_result and requested:
                status = "PARTIAL_RESPONSE"
            elif requested:
                status = "ERROR"
            else:
                status = "COMPLETE"
            batch_diagnostics.append({
                "batch_index": batch_count,
                "requested_count": len(batch),
                "returned_count": len(batch_result),
                "missing_count": len(requested),
                "retry_count": attempts,
                "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                "status": status,
                "error_type": batch_error,
            })
        self._snapshot_metadata[source_underlying] = {
            "snapshot_requested": len(symbols),
            "snapshot_received": len(fallback_result),
            "page_count": page_count,
            "batch_count": batch_count,
            "failed_batches": failed_batches,
            "retry_count": retry_count,
            "partial_responses": partial_responses,
            "bulk_error_type": bulk_error,
            "provider_missing_count": len(set(symbols) - set(fallback_result)),
            "provider_missing_sample": sorted(set(symbols) - set(fallback_result))[:10],
            "technical_loss_count": 0,
            "request_completeness": 1.0,
            "response_completeness": len(fallback_result) / len(symbols) if symbols else 1.0,
            "batch_diagnostics": batch_diagnostics,
            "collection_complete": len(fallback_result) == len(symbols) and failed_batches == 0,
        }
        return fallback_result

    @staticmethod
    def _quote_mid(snapshot: dict[str, Any]) -> float | None:
        quote = snapshot.get("latestQuote") or snapshot.get("latest_quote") or {}
        bid = _number(quote.get("bp", quote.get("bid_price"))) if isinstance(quote, dict) else None
        ask = _number(quote.get("ap", quote.get("ask_price"))) if isinstance(quote, dict) else None
        if bid is not None and ask is not None and ask >= bid:
            return (bid + ask) / 2
        return bid or ask

    @classmethod
    def _mark(cls, snapshot: dict[str, Any]) -> float | None:
        quote = cls._quote_mid(snapshot)
        if quote is not None:
            return quote
        trade = snapshot.get("latestTrade") or snapshot.get("latest_trade") or {}
        if isinstance(trade, dict):
            value = _number(trade.get("p", trade.get("price")))
            if value is not None:
                return value
        bar = snapshot.get("dailyBar") or snapshot.get("daily_bar") or {}
        return _number(bar.get("c", bar.get("close"))) if isinstance(bar, dict) else None

    @staticmethod
    def _timestamp(snapshot: dict[str, Any]) -> Any:
        for group in ("latestTrade", "latestQuote", "dailyBar"):
            value = snapshot.get(group) or {}
            if isinstance(value, dict) and value.get("t", value.get("timestamp")) is not None:
                return value.get("t", value.get("timestamp"))
        return snapshot.get("timestamp")

    @classmethod
    def _infer_option_spot(cls, contracts: Any, snapshots: Any) -> float | None:
        """Infer index spot from same-strike call-put parity when needed."""
        by_key: dict[str, dict[str, Any]] = {}
        values = contracts.values() if isinstance(contracts, dict) else contracts if isinstance(contracts, list) else []
        for item in values:
            if isinstance(item, dict):
                symbol = str(item.get("symbol") or item.get("S") or "")
                by_key[symbol] = item
        snapshot_map = snapshots if isinstance(snapshots, dict) else {}
        grouped: dict[float, dict[str, float]] = {}
        for key, contract in by_key.items():
            option_type = str(contract.get("type") or contract.get("option_type") or "").upper()
            strike = _number(contract.get("strike_price") or contract.get("strike"))
            snapshot = snapshot_map.get(key, {})
            if strike is None or option_type not in {"CALL", "PUT", "C", "P"}:
                continue
            price = cls._mark(snapshot if isinstance(snapshot, dict) else {})
            if price is not None:
                grouped.setdefault(strike, {})["C" if option_type.startswith("C") else "P"] = price
        if not grouped and isinstance(contracts, dict) and isinstance(snapshots, dict):
            for key in ("call", "put", "C", "P"):
                contract = contracts.get(key, {})
                snapshot = snapshots.get(key, {})
                strike = _number(contract.get("strike_price") or contract.get("strike"))
                price = cls._mark(snapshot) if isinstance(snapshot, dict) else None
                if strike is not None and price is not None:
                    grouped.setdefault(strike, {})["C" if key.lower().startswith("c") else "P"] = price
        for strike, prices in grouped.items():
            if "C" in prices and "P" in prices:
                return strike + prices["C"] - prices["P"]
        return None

    def _spot(self, asset: str, contracts: list[dict[str, Any]], snapshots: dict[str, dict[str, Any]]) -> float | None:
        definition = asset_definition(asset)
        if definition is None:
            return None
        if definition.source_underlying == "SPX":
            try:
                payload = self.client.market("v1beta1/indices/latest/values", {"index_symbols": "SPX"})
                for item in self._items(payload, "values"):
                    if str(item.get("symbol", "")).upper() == "SPX":
                        value = _number(item.get("value"))
                        if value is not None:
                            return value
            except AlpacaAPIError:
                pass
        else:
            symbol = definition.source_underlying
            payload = self.client.market("v2/stocks/snapshots", {"symbols": symbol, "feed": "iex"})
            values = payload.get(symbol) if isinstance(payload, dict) else None
            if isinstance(values, dict):
                value = self._mark(values)
                if value is not None:
                    return value
            try:
                payload = self.client.market(f"v2/stocks/{symbol}/snapshot", {"feed": "iex"})
                value = self._mark(payload)
                if value is not None:
                    return value
            except AlpacaAPIError:
                pass
        return self._infer_option_spot(contracts, snapshots)

    def _collect_one(self, asset: str) -> tuple[float | None, list[dict[str, Any]]]:
        definition = asset_definition(asset)
        assert definition is not None
        source_underlying = definition.source_underlying
        contracts = self._contracts(source_underlying)
        if not contracts:
            self._contract_metadata.setdefault(source_underlying, {
                "contracts_discovered": 0,
                "contracts_unique": 0,
                "contracts_filtered": 0,
                "normalized_contracts": 0,
                "collection_complete": True,
            })
            return None, []
        symbols = [str(item.get("symbol")) for item in contracts if item.get("symbol")]
        snapshots = self._snapshots(source_underlying, symbols)
        spot = self._spot(asset, contracts, snapshots)
        row_underlying = "NDX" if asset == "NASDAQ" else definition.source_underlying
        rows: list[dict[str, Any]] = []
        normalization_rejected: dict[str, int] = {}
        for contract in contracts:
            symbol = str(contract.get("symbol") or "")
            expiry = str(contract.get("expiration_date") or "")
            option_type = str(contract.get("type") or "").upper()
            strike = _number(contract.get("strike_price"))
            if not symbol:
                normalization_rejected["MISSING_REQUIRED_IDENTITY"] = normalization_rejected.get("MISSING_REQUIRED_IDENTITY", 0) + 1
                continue
            if not expiry:
                normalization_rejected["INVALID_EXPIRY"] = normalization_rejected.get("INVALID_EXPIRY", 0) + 1
                continue
            if strike is None:
                normalization_rejected["INVALID_STRIKE"] = normalization_rejected.get("INVALID_STRIKE", 0) + 1
                continue
            if option_type not in {"CALL", "PUT"}:
                normalization_rejected["INVALID_OPTION_TYPE"] = normalization_rejected.get("INVALID_OPTION_TYPE", 0) + 1
                continue
            snapshot = snapshots.get(symbol, {})
            greeks = snapshot.get("greeks") or {}
            bar = snapshot.get("dailyBar") or snapshot.get("daily_bar") or {}
            trade = snapshot.get("latestTrade") or snapshot.get("latest_trade") or {}
            volume = bar.get("v") if isinstance(bar, dict) else None
            if volume is None and isinstance(trade, dict):
                volume = trade.get("s")
            iv = snapshot.get("impliedVolatility", snapshot.get("implied_volatility"))
            rows.append(normalize_option(
                self.exchange, symbol, row_underlying, expiry, strike, option_type,
                asset=asset, source=self.source, spot=spot,
                open_interest=contract.get("open_interest"), volume=volume,
                mark_price=self._mark(snapshot), iv=iv,
                delta=greeks.get("delta"), gamma=greeks.get("gamma"), vega=greeks.get("vega"),
                theta=greeks.get("theta"), timestamp=self._timestamp(snapshot),
                oi_unit="contracts", contract_multiplier=contract.get("size") or 100,
                settlement_currency=definition.settlement_currency,
                source_provider="Alpaca", source_feed=self.feed,
                delay_seconds=900 if self.feed == "indicative" else 0,
                underlying_type=definition.underlying_type,
                source_underlying=source_underlying,
            ))
        contract_meta = dict(self._contract_metadata.get(source_underlying, {}))
        snapshot_meta = dict(self._snapshot_metadata.get(source_underlying, {}))
        self._contract_metadata[source_underlying] = {
            **contract_meta,
            **snapshot_meta,
            "contract_page_count": contract_meta.get("page_count", 0),
            "snapshot_page_count": snapshot_meta.get("page_count", 0),
            "page_count": contract_meta.get("page_count", 0),
            "normalized_contracts": len(rows),
            "normalized_received_contracts": sum(
                str(row.get("instrument")) in snapshots for row in rows
            ),
            "normalization_rejected": sum(normalization_rejected.values()),
            "normalization_rejected_reasons": normalization_rejected,
            "collection_complete": bool(contract_meta.get("collection_complete")) and bool(snapshot_meta.get("collection_complete")),
        }
        return spot, rows

    def collection_metadata(self, asset: str) -> dict[str, Any]:
        definition = asset_definition(asset)
        if definition is None:
            return {}
        return dict(self._contract_metadata.get(definition.source_underlying, {}))

    def get_available_option_assets(self, refresh: bool = False) -> list[dict[str, Any]]:
        if getattr(self.client, "configured", True) is False:
            return []
        if not refresh and self._catalog is not None and time.monotonic() - self._catalog_at < self.catalog_ttl:
            return [dict(item) for item in self._catalog]
        assets: list[dict[str, Any]] = []
        for symbol, definition in ALPACA_ASSETS.items():
            try:
                contracts = self._contracts(definition.source_underlying, refresh=refresh)
                expiries = sorted({str(item.get("expiration_date")) for item in contracts if item.get("expiration_date")})
                if contracts:
                    assets.append({**definition.as_dict(), "option_count": len(contracts), "expiries": expiries,
                                   "source_feed": self.feed, "delay_seconds": 900 if self.feed == "indicative" else 0})
                self._errors[symbol] = None
            except AlpacaAPIError as exc:
                self._errors[symbol] = str(exc)
        self._catalog = assets
        self._catalog_at = time.monotonic()
        return [dict(item) for item in assets]

    def source_status(self, asset: str) -> dict[str, Any]:
        error = self._errors.get(canonical_asset(asset))
        return {"state": "ERROR" if error else "IDLE", "error": error, "source": "ALPACA"}

    def collect(self, asset: str | None = None, underlying: str | None = None) -> tuple[float | None, list[dict[str, Any]]]:
        requested = asset or underlying
        if requested:
            selected = self._asset(requested)
            try:
                return self._collect_one(selected)
            except AlpacaAPIError as exc:
                self._errors[selected] = str(exc)
                raise
        combined: list[dict[str, Any]] = []
        spots: list[float] = []
        for selected in ALPACA_ASSETS:
            try:
                spot, rows = self._collect_one(selected)
            except AlpacaAPIError as exc:
                self._errors[selected] = str(exc)
                continue
            if spot is not None:
                spots.append(spot)
            combined.extend(rows)
        return (spots[0] if len(spots) == 1 else None), combined
