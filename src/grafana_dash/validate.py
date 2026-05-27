from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import yaml

from grafana_dash.config import ProjectConfig
from grafana_dash.render import render_grafana_dashboard


@dataclass(frozen=True)
class ValidationIssue:
    path: str
    message: str


def validate_repository(config: ProjectConfig, root: Path = Path(".")) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    seen_uids: Dict[str, str] = {}
    seen_titles: Dict[Tuple[str, str], str] = {}

    for resource_path in sorted((root / "dashboards" / "base").glob("**/*.yaml")):
        resource, dashboard = _load_resource(resource_path)
        if resource is None or dashboard is None:
            issues.append(ValidationIssue(str(resource_path), "failed to load GrafanaDashboard YAML"))
            continue

        issues.extend(validate_resource_metadata(config, resource_path, resource))
        issues.extend(validate_dashboard(config, resource_path, dashboard))

        uid = str(dashboard.get("uid", ""))
        if uid:
            if uid in seen_uids:
                issues.append(
                    ValidationIssue(str(resource_path), f"duplicate dashboard uid '{uid}' also in {seen_uids[uid]}")
                )
            else:
                seen_uids[uid] = str(resource_path)

        folder = str(resource.get("spec", {}).get("folder", ""))
        title = str(dashboard.get("title", ""))
        if folder and title:
            key = (folder, title)
            if key in seen_titles:
                issues.append(
                    ValidationIssue(
                        str(resource_path),
                        f"duplicate dashboard title '{title}' in folder '{folder}' also in {seen_titles[key]}",
                    )
                )
            else:
                seen_titles[key] = str(resource_path)

    return issues


def validate_resource_metadata(
    config: ProjectConfig, path: Path, resource: Mapping[str, Any]
) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    metadata = _mapping(resource.get("metadata"))
    annotations = _mapping(metadata.get("annotations"))
    spec = _mapping(resource.get("spec"))

    if resource.get("apiVersion") != "grafana.integreatly.org/v1beta1":
        issues.append(ValidationIssue(str(path), "apiVersion must be grafana.integreatly.org/v1beta1"))
    if resource.get("kind") != "GrafanaDashboard":
        issues.append(ValidationIssue(str(path), "kind must be GrafanaDashboard"))
    if not metadata.get("name"):
        issues.append(ValidationIssue(str(path), "metadata.name is required"))
    if metadata.get("namespace") != config.operator.namespace:
        issues.append(ValidationIssue(str(path), f"metadata.namespace must be {config.operator.namespace}"))
    if not annotations.get("grafana-dash.dev/owner"):
        issues.append(ValidationIssue(str(path), "metadata annotation grafana-dash.dev/owner is required"))
    if not annotations.get("grafana-dash.dev/folder"):
        issues.append(ValidationIssue(str(path), "metadata annotation grafana-dash.dev/folder is required"))
    if not annotations.get("grafana-dash.dev/target-env"):
        issues.append(ValidationIssue(str(path), "metadata annotation grafana-dash.dev/target-env is required"))
    if not spec.get("folder"):
        issues.append(ValidationIssue(str(path), "spec.folder is required"))
    if _mapping(_mapping(spec.get("instanceSelector")).get("matchLabels")) != config.operator.instance_selector:
        issues.append(ValidationIssue(str(path), "spec.instanceSelector.matchLabels must match config"))
    return issues


def validate_dashboard(config: ProjectConfig, path: Path, dashboard: Mapping[str, Any]) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    for field in ("uid", "title", "panels"):
        if field not in dashboard or dashboard[field] in ("", None):
            issues.append(ValidationIssue(str(path), f"dashboard field '{field}' is required"))

    if "id" in dashboard and dashboard.get("id") not in (None, 0):
        issues.append(ValidationIssue(str(path), "dashboard must not contain exported numeric id"))

    panels = dashboard.get("panels")
    if not isinstance(panels, list):
        issues.append(ValidationIssue(str(path), "dashboard panels must be a list"))
    else:
        for index, panel in enumerate(panels):
            issues.extend(_validate_panel(config, path, index, panel))

    refresh = dashboard.get("refresh")
    seconds = _parse_duration_seconds(refresh) if isinstance(refresh, str) else None
    if seconds is not None and seconds < config.policies.min_refresh_seconds:
        issues.append(
            ValidationIssue(
                str(path),
                f"dashboard refresh '{refresh}' is below policy minimum {config.policies.min_refresh_seconds}s",
            )
        )

    serialized = json.dumps(dashboard, sort_keys=True)
    for literal in config.policies.forbidden_literals:
        if literal and literal in serialized:
            issues.append(ValidationIssue(str(path), f"dashboard contains forbidden literal '{literal}'"))
    return issues


def check_render_deterministic(config: ProjectConfig, root: Path = Path(".")) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    for resource_path in sorted((root / "dashboards" / "base").glob("**/*.yaml")):
        resource, dashboard = _load_resource(resource_path)
        if resource is None or dashboard is None:
            issues.append(ValidationIssue(str(resource_path), "failed to load GrafanaDashboard YAML"))
            continue

        annotations = _mapping(_mapping(resource.get("metadata")).get("annotations"))
        labels = _mapping(_mapping(resource.get("metadata")).get("labels"))
        team_name = str(labels.get("grafana-dash.dev/team", ""))
        dashboard_name = resource_path.stem
        rendered = render_grafana_dashboard(
            dashboard=dashboard,
            config=config,
            team_name=team_name,
            dashboard_name=dashboard_name,
            folder=str(annotations.get("grafana-dash.dev/folder", "")),
            target_env=str(annotations.get("grafana-dash.dev/target-env", "prod")),
        )
        if resource_path.read_text() != rendered:
            issues.append(ValidationIssue(str(resource_path), "rendered output is not deterministic"))
    return issues


def _validate_panel(
    config: ProjectConfig, path: Path, index: int, panel: Any
) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    if not isinstance(panel, Mapping):
        return [ValidationIssue(str(path), f"panel[{index}] must be an object")]

    datasource = panel.get("datasource")
    if datasource is not None and not _datasource_allowed(config, datasource):
        issues.append(ValidationIssue(str(path), f"panel[{index}] uses unapproved datasource {datasource!r}"))

    targets = panel.get("targets", [])
    if isinstance(targets, list):
        for target_index, target in enumerate(targets):
            if not isinstance(target, Mapping):
                continue
            expr = target.get("expr") or target.get("query")
            if expr is not None and not str(expr).strip():
                issues.append(
                    ValidationIssue(str(path), f"panel[{index}].targets[{target_index}] has an empty query")
                )
            target_ds = target.get("datasource")
            if target_ds is not None and not _datasource_allowed(config, target_ds):
                issues.append(
                    ValidationIssue(
                        str(path),
                        f"panel[{index}].targets[{target_index}] uses unapproved datasource {target_ds!r}",
                    )
                )
    return issues


def _datasource_allowed(config: ProjectConfig, datasource: Any) -> bool:
    allowed = set(config.policies.allowed_datasources)
    if isinstance(datasource, str):
        return datasource in allowed
    if isinstance(datasource, Mapping):
        uid = datasource.get("uid")
        name = datasource.get("name")
        return str(uid) in allowed or str(name) in allowed
    return False


def _load_resource(path: Path) -> Tuple[Optional[Mapping[str, Any]], Optional[Mapping[str, Any]]]:
    try:
        resource = yaml.safe_load(path.read_text())
        dashboard_raw = _mapping(resource.get("spec")).get("json")
        dashboard = json.loads(dashboard_raw)
        return resource, dashboard
    except Exception:
        return None, None


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse_duration_seconds(value: Optional[str]) -> Optional[int]:
    if not value:
        return None
    match = re.fullmatch(r"(\d+)(ms|s|m|h)", value)
    if not match:
        return None
    amount = int(match.group(1))
    unit = match.group(2)
    if unit == "ms":
        return 0
    if unit == "s":
        return amount
    if unit == "m":
        return amount * 60
    if unit == "h":
        return amount * 3600
    return None
