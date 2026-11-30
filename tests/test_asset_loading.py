# free signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from charts import export_monitor_html


def _html(tmp_path: Path) -> str:
    return export_monitor_html(tmp_path / "monitor.html").read_text()


def _final_script(html: str) -> str:
    scripts = re.findall(r"<script(?: [^>]*)?>(.*?)</script>", html, re.DOTALL)
    assert scripts
    return scripts[-1]


def test_asset_loading_overlay_and_state_contract(tmp_path: Path) -> None:
    html = _html(tmp_path)
    for token in (
        'id="asset-loading"',
        "Loading market data…",
        "Loading ${normalized} data…",
        "assetLoading",
        "selectedAsset",
        "loadedAsset",
        "prefers-reduced-motion",
    ):
        assert token in html


def test_asset_switch_renders_payload_atomically(tmp_path: Path) -> None:
    script = _final_script(_html(tmp_path))
    assert "responseAsset!==normalized" in script
    assert "window.render(data);state.last=data;transition.loadedAsset=normalized" in script
    assert "setLoadingVisual('idle')" in script
    assert "updateExpiryOptions(true);requestSnapshot(transition.selectedAsset,true)" in script


def test_asset_loading_protects_dependent_controls_but_not_selector(tmp_path: Path) -> None:
    script = _final_script(_html(tmp_path))
    assert "#asset" not in script.split("function setDependentControlsDisabled", 1)[1].split("function setLoadingVisual", 1)[0]
    for selector in ("#expiry", "#strike-view", "#strike-mode", ".level-toggle", "[data-model]"):
        assert selector in script


def test_asset_loading_handles_error_abort_and_silent_refresh(tmp_path: Path) -> None:
    script = _final_script(_html(tmp_path))
    assert "error?.name==='AbortError'" in script
    assert "error.name='TimeoutError'" in script
    assert "ASSET_REQUEST_TIMEOUT_MS=45000" in script
    assert "Promise.race([request,timeout])" in script
    assert "showTransitionError(normalized,error)" in script
    assert "if(!assetSwitch&&transition.assetLoading)return" in script
    assert "window.load=function(){return requestSnapshot(transition.selectedAsset||$('asset')?.value||'BTC',false)}" in script
    assert "if(!(data.points||[]).length)" in script
    assert "unavailable for current filters" in script


def test_asset_request_gate_ignores_late_response_deterministically(tmp_path: Path) -> None:
    if shutil.which("node") is None:
        pytest.skip("node is required for the browser contract test")
    script = _final_script(_html(tmp_path))
    gate_line = next(line.strip() for line in script.splitlines() if line.strip().startswith("function createAssetRequestGate"))
    node_code = (
        f"{gate_line}\n"
        "const gate=createAssetRequestGate();"
        "const nasdaq=gate.begin();"
        "const spx=gate.begin();"
        "if(gate.isCurrent(nasdaq)||!gate.isCurrent(spx))process.exit(1);"
    )
    subprocess.run(["node", "-e", node_code], check=True, capture_output=True, text=True)
