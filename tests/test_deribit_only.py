# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from cache import OptionsCache
from charts import export_monitor_html
from exchange_clients import DeribitAdapter


def test_deribit_is_the_only_default_source():
    cache = OptionsCache({"DERIBIT": lambda: (100.0, [])})
    assert set(cache._status) == {"DERIBIT"}
    assert DeribitAdapter.exchange == "DERIBIT"


def test_non_deribit_rows_are_not_retained_from_legacy_snapshots(tmp_path):
    path = tmp_path / "legacy.json"
    path.write_text('{"collected_at":"2030-01-01T00:00:00+00:00","rows":[{"exchange":"OKX"},{"exchange":"DERIBIT","strike":100}],"spots":{"DERIBIT":100}}')
    cache = OptionsCache(lambda: (None, []), snapshot_dir=tmp_path)
    assert [row.get("exchange") for row in cache.snapshot()["rows"]] == ["DERIBIT"]


def test_monitor_exposes_deribit_as_source_without_exchange_switches(tmp_path):
    html = export_monitor_html(tmp_path / "monitor.html").read_text().upper()
    assert "DERIBIT BTC OPTIONS POSITIONING" in html
    assert "OKX" not in html and "BINANCE" not in html and "BYBIT" not in html
    assert "COMPARE" not in html and "AGGREGATE" not in html
