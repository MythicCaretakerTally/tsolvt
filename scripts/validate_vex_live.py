"""Run a safe, summarized live VEX validation for the configured sources."""
from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from alpaca_client import AlpacaAPIError
from deribit_client import DeribitAPIError
from exchange_clients import AlpacaOptionsAdapter, DeribitAdapter
from greeks import enrich_greek_exposures
from vex_validation import validate_vex_rows


def validate_asset(source: str, asset: str) -> dict[str, Any]:
    adapter = DeribitAdapter() if source == "DERIBIT" else AlpacaOptionsAdapter()
    spot, raw_rows = adapter.collect(asset)
    rows = enrich_greek_exposures(raw_rows, spot)
    result: dict[str, Any] = validate_vex_rows(rows, spot, source=source, asset=asset)
    expiry_candidates = sorted({str(row.get("expiry")) for row in rows if row.get("expiry")})
    if expiry_candidates:
        expiry = expiry_candidates[0]
        expiry_rows = [row for row in rows if str(row.get("expiry")) == expiry]
        expiry_result = validate_vex_rows(expiry_rows, spot, source=source, asset=asset)
        result["expiry_probe"] = {
            "expiry": expiry,
            "instrument_count": expiry_result["instrument_count"],
            "valid_vex_count": expiry_result["valid_vex_count"],
            "coverage": expiry_result["coverage"],
            "status": expiry_result["status"],
            "net_vex": expiry_result["net_vex"],
        }
    else:
        result["expiry_probe"] = None
    result.update({"timestamp": datetime.now(UTC).isoformat(), "source": source, "asset": asset, "spot": spot})
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/validation/vex_live_validation.json")
    args = parser.parse_args()
    assets = [("DERIBIT", "BTC"), ("DERIBIT", "ETH"), ("ALPACA", "SPX"), ("ALPACA", "NASDAQ")]
    results: list[dict[str, Any]] = []
    for source, asset in assets:
        try:
            result = validate_asset(source, asset)
        except (AlpacaAPIError, DeribitAPIError, OSError, TimeoutError, ValueError) as exc:
            result = {"timestamp": datetime.now(UTC).isoformat(), "source": source, "asset": asset, "status": "BLOCKED", "error_type": type(exc).__name__, "error": str(exc)}
        results.append(result)
        print(json.dumps({key: result.get(key) for key in ("source", "asset", "status", "spot", "instrument_count", "valid_vex_count", "coverage", "net_vex", "vex_poc", "error_type")}, sort_keys=True))
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"generated_at": datetime.now(UTC).isoformat(), "results": results}, indent=2, default=str))
    return 1 if any(result.get("status") == "FAIL" for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
