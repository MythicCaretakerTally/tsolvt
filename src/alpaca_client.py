# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Small authenticated REST client for Alpaca market and option APIs."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests


class AlpacaAPIError(RuntimeError):
    """Raised when Alpaca cannot provide the requested market data."""


def _local_env(name: str) -> str | None:
    """Read one value from the ignored project env file without logging it."""
    path = Path(__file__).resolve().parent.parent / ".env.local"
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        key, separator, value = line.partition("=")
        if separator and key.strip() == name:
            value = value.strip().strip('"').strip("'")
            return value or None
    return None


class AlpacaClient:
    """Authenticated client with safe configuration detection."""

    market_url = "https://data.alpaca.markets"
    trading_url = "https://paper-api.alpaca.markets"

    def __init__(self, session: requests.Session | None = None, timeout: float = 15.0,
                 api_key: str | None = None, secret_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("ALPACA_API_KEY") or _local_env("ALPACA_API_KEY")
        self.secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY") or _local_env("ALPACA_SECRET_KEY")
        self.timeout = float(timeout)
        self.session = session or requests.Session()
        self.session.headers.update({"Accept": "application/json", "User-Agent": "gex-btc/0.4"})
        if self.api_key and self.secret_key:
            self.session.headers.update({
                "APCA-API-KEY-ID": self.api_key,
                "APCA-API-SECRET-KEY": self.secret_key,
            })

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    def __repr__(self) -> str:
        return f"AlpacaClient(configured={self.configured!r}, timeout={self.timeout!r})"

    def _get(self, base_url: str, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.configured:
            raise AlpacaAPIError("ALPACA: configure ALPACA_API_KEY and ALPACA_SECRET_KEY")
        try:
            response = self.session.get(f"{base_url}/{path.lstrip('/')}", params=params or {}, timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            message = str(exc)
            for secret in (self.api_key, self.secret_key):
                if secret:
                    message = message.replace(secret, "[redacted]")
            raise AlpacaAPIError(f"ALPACA: falha HTTP/JSON: {message}") from exc
        if not isinstance(payload, dict):
            raise AlpacaAPIError("ALPACA: resposta inválida")
        return payload

    def market(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._get(self.market_url, path, params)

    def trading(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._get(self.trading_url, path, params)
