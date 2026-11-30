# free signals: https://194-242-56-10.sslip.io/m/gh
from datetime import UTC, datetime

from analytics import apply_change, build_view, filter_rows, gamma_flip
from cache import OptionsCache
from normalization import normalize_option


def make_row(strike: float, kind: str = "C", gex: float | None = None, **extra):
    fields = {"spot": 100, "open_interest": 10, "gamma": 0.01, "delta": 0.2, "gex": gex,
              "oi_unit": "BTC", "contract_multiplier": 1, "settlement_currency": "BTC",
              "timestamp": datetime(2030, 1, 1, tzinfo=UTC).timestamp() * 1000}
    fields.update(extra)
    return normalize_option("DERIBIT", f"BTC-{strike}-{kind}", "BTC", "2030-01-01T00:00:00+00:00", strike, kind, **fields)


def test_model_cards_change_with_model_and_preserve_units():
    rows = [make_row(95, "P", -20), make_row(100, "C", 30)]
    assert [card["label"] for card in build_view(rows, 100, "gex")["cards"]] == ["Net GEX", "GEX POC", "Gamma Flip", "Call Wall", "Put Wall"]
    oi_cards = build_view(rows, 100, "oi")["cards"]
    assert [card["label"] for card in oi_cards] == ["Total OI", "OI POC", "Call OI", "Put OI", "Put/Call Ratio"]
    assert build_view(rows, 100, "dex")["unit"] == "USD"


def test_vanna_and_charm_cards_report_coverage_without_fabrication():
    rows = [make_row(100, vanna=3, charm=-2)]
    rows[0]["vex_usd_1vol"] = 12.0
    vanna = build_view(rows, 100, "vanna")["cards"]
    charm = build_view(rows, 100, "charm")["cards"]
    assert vanna[0]["label"] == "Net VEX" and vanna[-1]["value"] == "1/1"
    assert charm[0]["label"] == "Net Charm" and charm[-1]["value"] == "1/1"


def test_material_and_near_spot_filters_are_deterministic():
    rows = [make_row(80, gex=1), make_row(95, gex=10), make_row(100, gex=100), make_row(120, gex=2)]
    assert {row["strike"] for row in filter_rows(rows, strike_mode="material", material_threshold=0.05)} == {95, 100}
    assert {row["strike"] for row in filter_rows(rows, strike_mode="near", range_pct=5, spot=100)} == {95, 100}
    assert {row["strike"] for row in filter_rows(rows, strike_mode="near", range_pct=20, spot=100)} == {80, 95, 100, 120}


def test_gamma_flip_interpolates_without_extrapolation():
    assert gamma_flip([90, 100, 110], [-10, 10, 20]) == 95
    assert gamma_flip([90, 100], [1, 2]) is None
    assert gamma_flip([90, 100], [0, 2]) == 90


def test_levels_keep_independent_walls_when_they_share_a_strike():
    rows = [make_row(100, "C", 20), make_row(100, "P", -20)]
    levels = build_view(rows, 100, "gex")["levels"]
    assert levels["call_wall"] == levels["put_wall"] == 100
    assert levels["vah"] is not None and levels["val"] is not None


def test_gex_wall_l1_preserves_existing_wall_and_l2_uses_next_distinct_strike():
    rows = [make_row(100, "C", 10), make_row(100, "C", 5), make_row(110, "C", 12),
            make_row(120, "C", 8), make_row(100, "P", -3), make_row(110, "P", -9),
            make_row(120, "P", -6)]
    levels = build_view(rows, 100, "gex", viewport_mode="all")["levels"]
    assert levels["call_wall"] == levels["call_wall_l1"] == 100
    assert levels["call_wall_l2"] == 110
    assert levels["put_wall"] == levels["put_wall_l1"] == 110
    assert levels["put_wall_l2"] == 120


def test_gex_wall_l2_is_null_when_only_one_strike_is_available():
    rows = [make_row(100, "C", 10), make_row(100, "P", -3)]
    levels = build_view(rows, 100, "gex", viewport_mode="all")["levels"]
    assert levels["call_wall_l1"] == 100 and levels["call_wall_l2"] is None
    assert levels["put_wall_l1"] == 100 and levels["put_wall_l2"] is None


def test_temporal_change_uses_contract_key_and_keeps_null_missing_values():
    current = [make_row(100, gex=15), make_row(110, gex=None, gamma=None)]
    previous = [make_row(100, gex=10), make_row(110, gex=5)]
    changed = apply_change(current, previous, "gex")
    assert changed[0]["gex"] == 5
    assert changed[0]["reference_value"] == 10
    assert changed[1]["gex"] is None


def test_non_deribit_rows_are_excluded_from_the_deribit_view():
    rows = [make_row(100, gex=10), {**make_row(100, gex=100), "exchange": "OTHER"}]
    result = build_view(filter_rows(rows), 100, "gex")
    assert result["metrics"]["count"] == 1


def test_cache_records_history_for_previous_reference():
    counter = {"value": 0}

    def collect():
        counter["value"] += 1
        return 100, [make_row(100, gex=float(counter["value"]))]

    cache = OptionsCache({"DERIBIT": collect}, history_limit=3)
    cache.refresh(); cache.refresh()
    assert len(cache.history()) == 2
    assert cache.history()[-1]["rows"][0]["gex"] == 2
