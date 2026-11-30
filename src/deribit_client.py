# free signals: https://194-242-56-10.sslip.io/m/gh
"""Small, defensive public Deribit API client."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class DeribitAPIError(RuntimeError):
    pass


class DeribitClient:
    def __init__(self, base_url: str = "https://www.deribit.com/api/v2", timeout: float = 20.0, retries: int = 4, session: requests.Session | None = None, cache_dir: str | Path | None = None) -> None:
        self.base_url, self.timeout, self.cache_dir = base_url.rstrip("/"), timeout, Path(cache_dir) if cache_dir else None
        self.session = session or requests.Session()
        if session is None:
            retry = Retry(total=retries, connect=retries, read=retries, status=retries, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504), allowed_methods=frozenset({"GET"}), raise_on_status=False)
            adapter = HTTPAdapter(max_retries=retry)
            self.session.mount("https://", adapter); self.session.mount("http://", adapter)
        if hasattr(self.session, "headers"):
            self.session.headers.update({"Accept": "application/json", "User-Agent": "gex-btc/0.1"})

    def get(self, method: str, params: dict[str, Any] | None = None, use_cache: bool = False) -> Any:
        params = params or {}
        cache_file = self._cache_file(method, params) if use_cache and self.cache_dir else None
        if cache_file and cache_file.exists():
            return json.loads(cache_file.read_text()) ["result"]
        try:
            response = self.session.get(f"{self.base_url}/{method.lstrip('/')}", params=params, timeout=self.timeout)
            if response.status_code == 429:
                raise DeribitAPIError(f"HTTP 429 em {method}: limite de requisições atingido")
            response.raise_for_status()
        except requests.RequestException as exc:
            raise DeribitAPIError(f"Falha HTTP em {method}: {exc}") from exc
        try:
            payload = response.json()
        except (ValueError, TypeError) as exc:
            raise DeribitAPIError(f"Resposta não-JSON em {method}: HTTP {response.status_code}") from exc
        if not isinstance(payload, dict) or "result" not in payload or "error" in payload:
            raise DeribitAPIError(f"Resposta Deribit inválida em {method}: {payload}")
        result = payload["result"]
        if result is None:
            raise DeribitAPIError(f"Resposta incompleta em {method}: result nulo")
        if cache_file:
            cache_file.parent.mkdir(parents=True, exist_ok=True); cache_file.write_text(json.dumps(payload))
        return result

    def collect_metadata(self, currency: str = "BTC", kind: str = "option", expired: bool = False) -> dict[str, Any]:
        params = {"currency": currency, "kind": kind, "expired": "true" if expired else "false"}
        return {"collected_at": datetime.now(UTC).isoformat(), "parameters": params, "instruments": self.get("public/get_instruments", params)}

    def _cache_file(self, method: str, params: dict[str, Any]) -> Path:
        key = method.replace("/", "_") + "_" + "_".join(f"{k}-{params[k]}" for k in sorted(params))
        return self.cache_dir / f"{key}.json"  # type: ignore[operator]
