from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from grafana_dash.config import Environment


@dataclass(frozen=True)
class ExportedDashboard:
    dashboard: Dict[str, Any]
    folder: Optional[str]


def fetch_dashboard_by_uid(environment: Environment, uid: str) -> ExportedDashboard:
    token = os.environ.get(environment.token_env)
    if not token:
        raise RuntimeError(
            f"missing Grafana API token. Set {environment.token_env} before exporting."
        )

    url = environment.grafana_url.rstrip("/") + f"/api/dashboards/uid/{uid}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    response = httpx.get(url, headers=headers, timeout=20)
    response.raise_for_status()
    payload = response.json()
    return parse_dashboard_response(payload)


def parse_dashboard_response(payload: Dict[str, Any]) -> ExportedDashboard:
    dashboard = payload.get("dashboard")
    if not isinstance(dashboard, dict):
        raise ValueError("Grafana response did not contain a dashboard object")

    meta = payload.get("meta") or {}
    folder = meta.get("folderTitle") if isinstance(meta, dict) else None
    return ExportedDashboard(dashboard=dashboard, folder=folder)

