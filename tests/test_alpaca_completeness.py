# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

from typing import Any

from alpaca_client import AlpacaAPIError
from exchange_clients import AlpacaOptionsAdapter


def _contract(index: int) -> dict[str, Any]:
    return {
        "symbol": f"SPXW300101{'C' if index % 2 == 0 else 'P'}{index:08d}",
        "expiration_date": "2030-01-01",
        "strike_price": str(4000 + index),
        "type": "call" if index % 2 == 0 else "put",
        "status": "active",
        "open_interest": "1",
        "size": "100",
    }


class PagedContractsClient:
    configured = True

    def __init__(self, pages: dict[str | None, tuple[list[dict[str, Any]], str | None]]) -> None:
        self.pages = pages
        self.trading_calls: list[dict[str, Any]] = []
        self.market_calls: list[dict[str, Any]] = []

    def trading(self, _path: str, params: dict[str, Any]) -> dict[str, Any]:
        self.trading_calls.append(params)
        items, next_token = self.pages.get(params.get("page_token"), ([], None))
        response: dict[str, Any] = {"option_contracts": items}
        if next_token:
            response["next_page_token"] = next_token
        return response

    def market(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        self.market_calls.append({"path": path, **params})
        if "/options/snapshots/" in path:
            raise AlpacaAPIError("force symbol-batch fallback")
        symbols = params["symbols"].split(",")
        return {"snapshots": {symbol: {"symbol": symbol} for symbol in symbols}}


class PartialSnapshotsClient(PagedContractsClient):
    def __init__(self, recovered: bool) -> None:
        super().__init__({None: ([], None)})
        self.recovered = recovered
        self.snapshot_attempts = 0

    def market(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        self.market_calls.append({"path": path, **params})
        if "/options/snapshots/" in path:
            raise AlpacaAPIError("force symbol-batch fallback")
        self.snapshot_attempts += 1
        symbols = params["symbols"].split(",")
        returned = symbols if self.recovered and self.snapshot_attempts > 1 else symbols[:max(0, len(symbols) - 2)]
        return {"snapshots": {symbol: {"symbol": symbol} for symbol in returned}}


def test_contract_pagination_collects_more_than_5000_without_default_cap() -> None:
    contracts = [_contract(index) for index in range(5501)]
    pages = {
        None: (contracts[:2500], "token-2"),
        "token-2": (contracts[2500:5000], "token-3"),
        "token-3": (contracts[5000:], None),
    }
    client = PagedContractsClient(pages)
    adapter = AlpacaOptionsAdapter(client, max_expiry_days=2000)

    result = adapter._contracts("SPX")

    assert len(result) == 5501
    metadata = adapter._contract_metadata["SPX"]
    assert metadata["page_count"] == 3
    assert metadata["contracts_unique"] == 5501
    assert metadata["collection_complete"] is True


def test_contract_pages_are_deduplicated_by_symbol() -> None:
    contracts = [_contract(index) for index in range(5)]
    pages = {
        None: (contracts[:3], "token-2"),
        "token-2": ([contracts[2], contracts[3], contracts[4]], None),
    }
    adapter = AlpacaOptionsAdapter(PagedContractsClient(pages), max_expiry_days=2000)

    result = adapter._contracts("SPX")

    assert len(result) == 5
    assert len({item["symbol"] for item in result}) == 5


def test_repeated_contract_page_token_is_not_reported_complete() -> None:
    contracts = [_contract(index) for index in range(2)]
    pages = {None: (contracts, "loop"), "loop": (contracts, "loop")}
    adapter = AlpacaOptionsAdapter(PagedContractsClient(pages), max_expiry_days=2000)

    adapter._contracts("SPX")

    assert adapter._contract_metadata["SPX"]["collection_complete"] is False


def test_snapshot_fallback_batches_all_missing_symbols() -> None:
    client = PagedContractsClient({None: ([], None)})
    adapter = AlpacaOptionsAdapter(client, max_expiry_days=2000)
    adapter.batch_size = 2
    symbols = [f"OPT{index}" for index in range(5)]

    snapshots = adapter._snapshots("SPX", symbols)

    assert set(snapshots) == set(symbols)
    metadata = adapter._snapshot_metadata["SPX"]
    assert metadata["snapshot_requested"] == 5
    assert metadata["snapshot_received"] == 5
    assert metadata["batch_count"] == 3
    assert metadata["collection_complete"] is True


def test_partial_snapshot_retries_only_missing_symbols() -> None:
    client = PartialSnapshotsClient(recovered=True)
    adapter = AlpacaOptionsAdapter(client, max_expiry_days=2000)
    adapter.batch_size = 5

    snapshots = adapter._snapshots("SPX", [f"OPT{index}" for index in range(5)])

    assert len(snapshots) == 5
    metadata = adapter._snapshot_metadata["SPX"]
    assert metadata["retry_count"] == 1
    assert metadata["partial_responses"] == 1
    assert metadata["response_completeness"] == 1.0
    assert metadata["batch_diagnostics"][0]["status"] == "COMPLETE"


def test_partial_snapshot_is_classified_as_provider_missing_after_bounded_retries() -> None:
    client = PartialSnapshotsClient(recovered=False)
    adapter = AlpacaOptionsAdapter(client, max_expiry_days=2000)
    adapter.batch_size = 5

    snapshots = adapter._snapshots("SPX", [f"OPT{index}" for index in range(5)])

    assert len(snapshots) == 3
    metadata = adapter._snapshot_metadata["SPX"]
    assert metadata["provider_missing_count"] == 2
    assert metadata["technical_loss_count"] == 0
    assert metadata["collection_complete"] is False
