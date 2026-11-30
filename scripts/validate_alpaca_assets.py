"""Summarized live discovery and model-coverage validation for Alpaca assets."""
from __future__ import annotations

import argparse
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from alpaca_client import AlpacaAPIError
from assets import ALPACA_ASSETS
from exchange_clients import AlpacaOptionsAdapter
from greeks import enrich_greek_exposures

TARGET_ASSETS = ("SPY", "IWM", "TLT", "GLD", "NVDA", "IBIT", "TSLA", "AAPL", "META", "AMZN", "MSFT")
MODEL_FIELDS = {"OI": "oi_normalized", "GEX": "gex", "DEX": "dex",
                "VEX": "vex_usd_1vol", "CHARM": "charm_exposure"}


def _finite(value: Any) -> bool:
    try:
        return value is not None and not isinstance(value, bool) and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _coverage(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    valid = sum(_finite(row.get(field)) for row in rows)
    total = len(rows)
    return {"valid": valid, "total": total, "coverage": valid / total if total else 0.0}


def summarize_asset(adapter: AlpacaOptionsAdapter, asset: str,
                    discovery: dict[str, Any] | None) -> dict[str, Any]:
    definition = ALPACA_ASSETS[asset]
    base: dict[str, Any] = {
        "asset": asset, "source": "ALPACA", "underlying": definition.source_underlying,
        "discovery": "PASS" if discovery else "BLOCKED", "status": "BLOCKED" if not discovery else "PARTIAL",
    }
    if not discovery:
        return base
    try:
        spot, raw_rows = adapter.collect(asset)
        rows = enrich_greek_exposures(raw_rows, spot)
    except (AlpacaAPIError, OSError, TimeoutError, ValueError) as exc:
        return {**base, "status": "NOT_EXECUTED", "error_type": type(exc).__name__}
    metadata = adapter.collection_metadata(asset)
    contracts = {str(row.get("instrument")) for row in rows if row.get("instrument")}
    expiries = {str(row.get("expiry")) for row in rows if row.get("expiry")}
    strikes = {float(row["strike"]) for row in rows if _finite(row.get("strike"))}
    calls = sum(str(row.get("option_type", "")).upper().startswith("C") for row in rows)
    puts = sum(str(row.get("option_type", "")).upper().startswith("P") for row in rows)
    model_coverage = {model: _coverage(rows, field) for model, field in MODEL_FIELDS.items()}
    field_presence = {field: _coverage(rows, field) for field in
                      ("oi_normalized", "iv", "delta", "gamma", "estimated_vanna", "charm")}
    missing_inputs = {name: field_presence[field]["total"] - field_presence[field]["valid"]
                      for name, field in (("missing_oi", "oi_normalized"), ("missing_iv", "iv"),
                                          ("missing_delta", "delta"), ("missing_gamma", "gamma"),
                                          ("missing_vanna_inputs", "estimated_vanna"),
                                          ("missing_charm_inputs", "charm"))}
    complete = bool(metadata.get("collection_complete"))
    base.update({
        "asset_exists": True, "options_available": True,
        "contracts_discovered": metadata.get("contracts_discovered", discovery.get("option_count", 0)),
        "contracts_unique": metadata.get("contracts_unique", len(contracts)),
        "contracts_expected": metadata.get("expected_for_market_data", len(contracts)),
        "pages": metadata.get("page_count"),
        "contracts_normalized": len(rows),
        "normalized_received": metadata.get("normalized_received_contracts", len(rows)),
        "normalization_completeness": (
            metadata.get("normalized_received_contracts", len(rows)) / metadata.get("snapshot_received", len(rows))
            if metadata.get("snapshot_received", len(rows)) else 0.0
        ),
        "market_data_requested": metadata.get("snapshot_requested"),
        "market_data_received": metadata.get("snapshot_received"), "collection_complete": complete,
        "provider_missing": metadata.get("provider_missing_count", 0),
        "technical_loss": metadata.get("technical_loss_count", 0),
        "request_completeness": metadata.get("request_completeness"),
        "response_completeness": metadata.get("response_completeness"),
        "normalization_rejected": metadata.get("normalization_rejected", 0),
        "retry_count": metadata.get("retry_count", 0),
        "partial_responses": metadata.get("partial_responses", 0),
        "batch_count": metadata.get("batch_count", 0),
        "expiries": len(expiries), "strikes": len(strikes), "calls": calls, "puts": puts,
        "spot": spot if _finite(spot) and float(spot) > 0 else None,
        "models": model_coverage,
        "field_presence": field_presence,
        "missing_input_breakdown": missing_inputs,
        "data_quality": "LIVE" if complete else "PARTIAL",
        "status": "READY" if complete and model_coverage["OI"]["valid"] else "PARTIAL",
    })
    return base


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/validation/alpaca_collection_completeness.json")
    args = parser.parse_args()
    adapter = AlpacaOptionsAdapter()
    discovery_error: str | None
    try:
        catalog = adapter.get_available_option_assets(refresh=True)
    except (AlpacaAPIError, OSError, TimeoutError, ValueError) as exc:
        catalog = []
        discovery_error = type(exc).__name__
    else:
        discovery_error = None
    by_symbol = {str(item.get("symbol", "")).upper(): item for item in catalog}
    results = [summarize_asset(adapter, asset, by_symbol.get(asset)) for asset in TARGET_ASSETS]
    matrix = []
    for item in results:
        models = item.get("models", {})
        matrix.append({"asset": item["asset"], "discovery": item.get("discovery"),
                       "contracts": item.get("contracts_normalized"),
                       "collection_complete": item.get("collection_complete"),
                       **{model: models.get(model, {}).get("coverage") for model in MODEL_FIELDS},
                       "data_quality": item.get("data_quality"), "status": item.get("status")})
    report = {"generated_at": datetime.now(UTC).isoformat(), "source": "ALPACA",
              "discovery_error_type": discovery_error, "results": results, "matrix": matrix}
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(report, indent=2, sort_keys=True, default=str)
    target.write_text(serialized)
    if target.name == "alpaca_collection_completeness.json":
        target.with_name("alpaca_asset_coverage.json").write_text(serialized)
    for result in results:
        print(json.dumps({key: result.get(key) for key in
                          ("asset", "underlying", "discovery", "status", "contracts_normalized",
                           "collection_complete", "spot", "models", "error_type")}, sort_keys=True))
    return 1 if any(item.get("status") == "BLOCKED" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
