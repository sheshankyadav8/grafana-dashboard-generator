from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from grafana_dash.config import ProjectConfig
from grafana_dash.normalize import dashboard_json_block, sanitize_name


def render_grafana_dashboard(
    *,
    dashboard: Dict[str, Any],
    config: ProjectConfig,
    team_name: str,
    dashboard_name: str,
    folder: Optional[str] = None,
    target_env: str = "prod",
) -> str:
    team = config.team(team_name)
    resource_name = sanitize_name(f"{team_name}-{dashboard_name}")
    folder_name = folder or team.folder
    doc = {
        "apiVersion": "grafana.integreatly.org/v1beta1",
        "kind": "GrafanaDashboard",
        "metadata": {
            "name": resource_name,
            "namespace": config.operator.namespace,
            "labels": {
                "app.kubernetes.io/managed-by": "grafana-dashboard-generator",
                "grafana-dash.dev/team": team.name,
            },
            "annotations": {
                "grafana-dash.dev/owner": team.owner,
                "grafana-dash.dev/folder": folder_name,
                "grafana-dash.dev/target-env": target_env,
            },
        },
        "spec": {
            "folder": folder_name,
            "instanceSelector": {
                "matchLabels": config.operator.instance_selector,
            },
            "json": dashboard_json_block(dashboard),
        },
    }
    return yaml.safe_dump(doc, sort_keys=False, width=1000)


def output_path(team_name: str, dashboard_name: str) -> Path:
    return Path("dashboards") / "base" / sanitize_name(team_name) / f"{sanitize_name(dashboard_name)}.yaml"


def write_dashboard_resource(
    *,
    dashboard: Dict[str, Any],
    config: ProjectConfig,
    team_name: str,
    dashboard_name: str,
    folder: Optional[str] = None,
    target_env: str = "prod",
) -> Path:
    path = output_path(team_name, dashboard_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        render_grafana_dashboard(
            dashboard=dashboard,
            config=config,
            team_name=team_name,
            dashboard_name=dashboard_name,
            folder=folder,
            target_env=target_env,
        )
    )
    return path

