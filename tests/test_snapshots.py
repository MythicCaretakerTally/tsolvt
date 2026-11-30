# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import plotly.graph_objects as go

from charts import export_html
from snapshots import compare_snapshots


def test_snapshot_comparison_detects_delta_and_levels():
    old = {"spot": 100, "rows": [{"strike": 100, "expiry": "D0", "net_gex": 10, "oi": 2}], "levels": {"supports": [95]}}
    new = {"spot": 102, "rows": [{"strike": 100, "expiry": "D0", "net_gex": 15, "oi": 3}, {"strike": 110, "expiry": "D1", "net_gex": -2, "oi": 1}], "levels": {"supports": [95, 90]}}
    result = compare_snapshots(old, new)
    assert result["delta_net_gex"] == 3
    assert result["delta_oi"] == 2
    assert result["new_strikes"] == [110.0]


def test_html_can_refresh_automatically(tmp_path):
    path = export_html({"gex": go.Figure()}, {"spot": 100}, tmp_path / "report.html", refresh_seconds=30)
    content = path.read_text()
    assert 'http-equiv="refresh" content="30"' in content
