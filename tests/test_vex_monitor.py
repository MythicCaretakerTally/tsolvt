from analytics import build_view


def test_vex_view_uses_usd_one_vol_series_not_legacy_vanna_exposure() -> None:
    view = build_view(
        [
            {"exchange": "DERIBIT", "underlying": "BTC", "asset": "BTC", "strike": 100,
             "option_type": "C", "vex_usd_1vol": 250.0, "vanna_exposure": 9999.0},
        ],
        100.0,
        "vanna",
    )
    assert view["model_label"] == "VEX"
    assert view["unit"] == "USD / 1 vol pt"
    assert view["points"][0]["total"] == 250.0
    assert view["cards"][0] == {"label": "Net VEX", "value": 250.0, "unit": "USD / 1 vol pt"}


def test_vex_source_policy_is_estimated_and_native_is_not_required() -> None:
    from greeks import NATIVE_VANNA_SUPPORTED, enrich_greek_exposures

    assert NATIVE_VANNA_SUPPORTED == {"DERIBIT": False, "ALPACA": False}
    row = {"exchange": "DERIBIT", "strike": 100.0, "option_type": "C", "iv": 0.25,
           "oi_normalized": 2.0, "expiry": "2030-01-01T00:00:00+00:00"}
    enriched = enrich_greek_exposures([row], 100.0)
    assert enriched[0]["native_vanna_for_vex"] is False
    assert enriched[0]["vex_source"] == "estimated"


def test_chex_view_uses_canonical_usd_calendar_day_series() -> None:
    view = build_view(
        [{"exchange": "DERIBIT", "underlying": "BTC", "asset": "BTC", "strike": 100,
          "option_type": "C", "chex_usd_1day": -4.75, "charm_exposure": 999.0}],
        100.0, "chex",
    )
    assert view["model_label"] == "CHEX"
    assert view["unit"] == "USD / calendar day"
    assert view["points"][0]["total"] == -4.75
    assert view["cards"][0] == {"label": "Net CHEX", "value": -4.75, "unit": "USD / calendar day"}
