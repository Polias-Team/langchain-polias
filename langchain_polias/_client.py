"""Small HTTP client for the Polias API."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import requests

DEFAULT_BASE_URL = "https://api.polias.eu/v1"


def resolve_api_key(api_key: Optional[str]) -> str:
    key = api_key or os.environ.get("POLIAS_API_KEY")
    if not key:
        raise ValueError(
            "A Polias API key is required: pass api_key or set POLIAS_API_KEY."
        )
    return key


def get_json(
    path: str,
    params: Dict[str, Any],
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 20.0,
) -> Dict[str, Any]:
    params = {k: v for k, v in params.items() if v not in (None, "", [])}
    response = requests.get(
        f"{base_url.rstrip('/')}{path}",
        params=params,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        timeout=timeout,
    )
    if response.status_code >= 400:
        try:
            message = response.json().get("error", response.text)
        except ValueError:
            message = response.text
        raise ValueError(f"Polias API error {response.status_code}: {message}")
    return response.json()
