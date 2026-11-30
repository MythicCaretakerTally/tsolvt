# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from vex_validation import validate_vex_rows


def _rows():
    return [
        {"exchange": "DERIBIT", "asset": "BTC", "underlying": "BTC", "strike": 100.0,
         "option_type": "C", "expiry": "2030-01-01", "iv": 0.25, "time_to_expiry": 1.0,
         "oi_normalized": 10.0, "estimated_vanna": 2.0, "vex_1vol": 0.2,
         "vex_usd_1vol": 20.0, "vex_source": "estimated",
         "vex_usd_1vol_unit": "USD_DELTA_PER_VOL_POINT"},
        {"exchange": "DERIBIT", "asset": "BTC", "underlying": "BTC", "strike": 110.0,
         "option_type": "P", "expiry": "2030-01-01", "iv": 0.25, "time_to_expiry": 1.0,
         "oi_normalized": 10.0, "estimated_vanna": -1.0, "vex_1vol": -0.1,
         "vex_usd_1vol": -10.0, "vex_source": "estimated",
         "vex_usd_1vol_unit": "USD_DELTA_PER_VOL_POINT"},
    ]


def test_vex_sanity_checks_reconcile_finite_values_and_formula():
    result = validate_vex_rows(_rows(), 100.0, source="DERIBIT", asset="BTC")
    assert result["status"] == "PASS"
    assert result["coverage"] == 1.0
    assert result["net_vex"] == 10.0
    assert all(result["checks"][f"SC-VEX-{index:03d}"]["status"] != "FAIL" for index in range(1, 24))


def test_vex_missing_inputs_are_null_and_not_zero():
    rows = _rows() + [{"exchange": "DERIBIT", "asset": "BTC", "strike": 120.0,
                       "option_type": "C", "oi_normalized": 1.0, "vex_source": "unavailable",
                       "vex_usd_1vol": None}]
    result = validate_vex_rows(rows, 100.0, source="DERIBIT", asset="BTC")
    assert result["coverage"] == 2 / 3
    assert result["checks"]["SC-VEX-009"]["status"] == "PASS"


def test_vex_sanity_rejects_non_finite_output():
    rows = _rows()
    rows[0]["vex_usd_1vol"] = float("nan")
    result = validate_vex_rows(rows, 100.0, source="DERIBIT", asset="BTC")
    assert result["checks"]["SC-VEX-001"]["status"] == "FAIL"
    assert result["status"] == "FAIL"


def test_vex_expiry_buckets_reconcile_without_leakage():
    rows = _rows()
    rows[1]["expiry"] = "2030-02-01"
    result = validate_vex_rows(rows, 100.0, source="DERIBIT", asset="BTC")
    assert result["checks"]["SC-VEX-011"]["status"] == "PASS"
    assert result["checks"]["SC-VEX-011"]["expiry_count"] == 2
