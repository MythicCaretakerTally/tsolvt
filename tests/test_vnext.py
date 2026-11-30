# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from datetime import UTC, datetime, timedelta

from analytics import build_view
from greeks import black_scholes_greeks, enrich_greek_exposures
from viewport import calculate_strike_ticks, calculate_strike_viewport


def test_viewport_auto_concentrates_and_keeps_spot_visible():
    result = calculate_strike_viewport([60_000, 64_000, 64_500, 65_000, 65_500, 70_000], [0, 1, 100, 80, 60, 0], 64_700)
    assert result["y_min"] <= 64_700 <= result["y_max"]
    assert result["y_max"] - result["y_min"] < 10_000
    assert len(result["tick_values"]) <= 14


def test_viewport_modes_all_near_and_zero_exposure():
    strikes = [60_000, 64_000, 65_000, 70_000]
    assert calculate_strike_viewport(strikes, [0, 0, 0, 0], 64_500)["material_strikes"] == []
    assert calculate_strike_viewport(strikes, [1, 1, 1, 1], 64_500, "all")["y_min"] == 60_000
    near = calculate_strike_viewport(strikes, [1, 1, 1, 1], 64_500, "near", 5)
    assert near["y_min"] <= 64_500 <= near["y_max"]


def test_adaptive_ticks_are_bounded():
    ticks = calculate_strike_ticks(60_000, 70_000, [60_000 + 250 * i for i in range(41)], 10)
    assert 1 < len(ticks) <= 11


def test_vanna_and_charm_are_finite_for_call_and_put():
    call = black_scholes_greeks(65_000, 65_000, 30 / 365, 0.6, "C")
    put = black_scholes_greeks(65_000, 65_000, 30 / 365, 0.6, "P")
    assert call["vanna"] is not None and put["vanna"] is not None
    assert call["charm"] is not None and put["charm"] is not None
    assert all(value is not None for value in call.values())


def test_greek_estimate_source_exposure_and_invalid_inputs():
    expiry = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    rows = [{"strike": 65_000, "option_type": "C", "expiry": expiry, "iv": 0.6, "oi_normalized": 2.0}]
    enriched = enrich_greek_exposures(rows, 65_000)
    assert enriched[0]["vanna_source"] == "estimated"
    assert enriched[0]["vanna_exposure"] is not None
    missing = enrich_greek_exposures([{**rows[0], "iv": None}], 65_000)
    assert missing[0]["vanna"] is None and missing[0]["vanna_exposure"] is None
    invalid = black_scholes_greeks(0, 65_000, 30 / 365, 0.6, "C")
    assert all(value is None for value in invalid.values())


def test_structure_cards_exist_for_every_model_and_levels_group_data():
    rows = [
        {"exchange": "DERIBIT", "strike": 65_000, "option_type": "C", "gex": 2, "dex": 1, "oi_normalized": 3, "vanna": 1, "charm": 1, "vanna_exposure": 3, "charm_exposure": 3},
        {"exchange": "DERIBIT", "strike": 65_000, "option_type": "P", "gex": -2, "dex": -1, "oi_normalized": 2, "vanna": 1, "charm": -1, "vanna_exposure": 2, "charm_exposure": -2},
    ]
    for model in ("gex", "oi", "dex", "vanna", "charm"):
        view = build_view(rows, 65_000, model)
        labels = {card["label"] for card in view["structure_cards"]}
        assert {"BTC Spot", "Net GEX", "GEX POC", "Call Wall", "Put Wall", "Total OI"} <= labels
