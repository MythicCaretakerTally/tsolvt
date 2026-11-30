from charts import export_monitor_html


def test_card_rail_and_market_structure_contract(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert "structure_cards" in content
    assert "Market Structure" in content
    assert "secondary-grid" in content
    assert "primary-card" in content


def test_card_formatting_context_and_tooltip_contract(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    for marker in (
        "compactNumber",
        "fullMoney",
        "distanceFromSpot",
        "Put-heavy",
        "Call-heavy",
        "Positive exposure",
        "Negative exposure",
        "font-variant-numeric:tabular-nums",
    ):
        assert marker in content
    assert "maximumFractionDigits:2" in content


def test_card_layout_is_responsive_and_shadowless(tmp_path):
    content = export_monitor_html(tmp_path / "monitor.html").read_text()
    assert "grid-template-columns:repeat(6,minmax(0,1fr))" in content
    assert "grid-template-columns:repeat(3,minmax(0,1fr))" in content
    assert "grid-template-columns:repeat(2,minmax(0,1fr))" in content
    assert ".cards .card{border:0" in content
    assert ".cards .card{border:0;border-right" in content
