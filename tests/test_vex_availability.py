# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient

from cache import OptionsCache
from charts import export_monitor_html
from normalization import normalize_option
from server import create_app  # type: ignore[attr-defined]


def _row(with_vex: bool = True, missing_greeks: bool = False) -> dict[str, object]:
    row = cast(dict[str, object], normalize_option(
        "DERIBIT", "BTC-100-C", "BTC", "2030-01-01T00:00:00+00:00", 100, "C",
        spot=100, open_interest=10, oi_unit="BTC", contract_multiplier=1,
        settlement_currency="BTC", iv=0.25,
    ))
    if missing_greeks:
        row["delta"] = None
        row["gamma"] = None
    if with_vex:
        row["vex_usd_1vol"] = 3.5
    return row


def _app(row: dict[str, object]) -> tuple[OptionsCache, Any]:
    cache = OptionsCache(lambda: (100.0, [row]), asset_discovery=lambda: [{"symbol": "BTC", "source": "DERIBIT"}])
    cache.refresh("BTC")
    return cache, create_app(cache, refresh_seconds=3600)


def _replace_cached_row(cache: OptionsCache, row: dict[str, object]) -> None:
    cache._rows_by_key["DERIBIT:BTC"] = [row]


def test_vex_availability_uses_finite_canonical_series_even_when_stale() -> None:
    cache, app = _app(_row())
    _replace_cached_row(cache, _row())
    cache._asset_status["DERIBIT:BTC"]["state"] = "STALE"
    with TestClient(app) as client:
        payload = client.get("/api/snapshot?asset=BTC&model=gex").json()
    assert payload["source_quality"]["vex_available"] is True
    assert payload["source_quality"]["vex_valid_count"] == 1


def test_vex_availability_survives_partial_quality() -> None:
    cache, app = _app(_row())
    partial = _row()
    partial["delta"] = None
    partial["gamma"] = None
    _replace_cached_row(cache, partial)
    with TestClient(app) as client:
        payload = client.get("/api/snapshot?asset=BTC&model=gex").json()
    assert payload["data_quality"]["label"] == "PARTIAL"
    assert payload["source_quality"]["vex_available"] is True


def test_legacy_or_all_null_vex_remains_unavailable() -> None:
    cache, app = _app(_row())
    legacy = _row()
    legacy["vex_usd_1vol"] = None
    _replace_cached_row(cache, legacy)
    with TestClient(app) as client:
        payload = client.get("/api/snapshot?asset=BTC&model=gex").json()
    assert payload["source_quality"]["vex_available"] is False
    assert payload["source_quality"]["vex_valid_count"] == 0
    assert payload["source_quality"]["vex_unavailable_reason"] == "NO_VEX_DATA"


def test_vex_model_routes_to_vex_usd_series() -> None:
    cache, app = _app(_row())
    modern = _row()
    modern["vex_usd_1vol"] = 3.5
    _replace_cached_row(cache, modern)
    with TestClient(app) as client:
        payload = client.get("/api/snapshot?asset=BTC&model=vanna").json()
    assert payload["model_label"] == "VEX"
    assert payload["unit"] == "USD / 1 vol pt"
    assert payload["points"][0]["total"] == 3.5


def test_chex_model_routes_to_canonical_series_and_legacy_charm_stays_available() -> None:
    cache, app = _app(_row())
    modern = _row()
    modern["chex_usd_1day"] = -4.75
    modern["charm_exposure"] = -0.0475
    _replace_cached_row(cache, modern)
    with TestClient(app) as client:
        chex = client.get("/api/snapshot?asset=BTC&model=chex").json()
        charm = client.get("/api/snapshot?asset=BTC&model=charm").json()
    assert chex["model_label"] == "CHEX"
    assert chex["unit"] == "USD / calendar day"
    assert chex["points"][0]["total"] == -4.75
    assert charm["model_label"] == "CHARM"
    assert charm["unit"] == "OI*Δ/day"
    assert charm["points"][0]["total"] == -0.0475


def test_monitor_keeps_only_vex_display_model_and_finite_eligibility(tmp_path: Path) -> None:
    html = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert "['chex','CHEX']" in html
    assert "data-model=\"vex\"" not in html
    assert "data-model=\"charm\"" not in html
    assert "function hasFiniteVex(data)" in html
    assert "Number.isFinite(Number(row?.vex_usd_1vol))" in html
