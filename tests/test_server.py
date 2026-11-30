# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from pathlib import Path

from fastapi.testclient import TestClient

from cache import OptionsCache
from charts import export_monitor_html
from server import create_app


def test_monitor_route_creates_missing_html(tmp_path, monkeypatch):
    target = tmp_path / "data" / "monitor.html"

    def fake_export(path):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("<!doctype html><title>GEX BTC</title>")
        return target

    app = create_app(OptionsCache({}), refresh_seconds=60)
    app.state.monitor_path = target
    monkeypatch.setattr("server.export_monitor_html", fake_export)
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.text.startswith("<!doctype html>")
    assert Path(target).exists()


def test_monitor_template_contains_single_chart_controls(tmp_path):
    path = export_monitor_html(tmp_path / "monitor.html")
    content = path.read_text()
    assert content.count('id="plot"') == 1
    for label in ("EXPIRY BREAKDOWN", "CHANGE", "MATERIAL", "Gamma Flip", "Levels"):
        assert label in content


def test_monitor_template_keeps_visual_contracts(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    for visual_contract in ("filter-group", "secondary-cards", "model-metrics", "chart-context", "analytics-list", 'id="compatibility"'):
        assert visual_contract in content


def test_monitor_template_labels_filter_controls_without_changing_ids(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    lowered = content.upper()
    for label in ("EXPIRY", "RANGE", "STRIKES", "ASSET", "VIEW", "MODE", "VISUALIZATION"):
        assert label in lowered
    for control_id in ("expiry", "strike-view", "strike-mode", "asset", "chart-mode", "comparison"):
        assert f'for="{control_id}"' in content or f'id="{control_id}"' in content


def test_monitor_template_sorts_assets_by_display_label_and_preserves_selection(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert "const sortedAssets=catalog.map((asset,index)=>({asset,index})).sort" in content
    assert "a.asset.label||a.asset.symbol" in content
    assert "aLabel.toUpperCase(),bKey=bLabel.toUpperCase()" in content
    assert "const current=select.value||transition.selectedAsset" in content
    assert "const selected=[...select.options].some(x=>x.value===current)?current" in content
