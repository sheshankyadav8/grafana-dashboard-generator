from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

import yaml


DEFAULT_CONFIG_PATH = "grafana-dashboard-generator.yaml"


@dataclass(frozen=True)
class Environment:
    name: str
    grafana_url: str
    token_env: str


@dataclass(frozen=True)
class Team:
    name: str
    owner: str
    folder: str


@dataclass(frozen=True)
class OperatorConfig:
    namespace: str
    instance_selector: Dict[str, str]


@dataclass(frozen=True)
class PolicyConfig:
    allowed_datasources: List[str] = field(default_factory=list)
    forbidden_literals: List[str] = field(default_factory=list)
    min_refresh_seconds: int = 30


@dataclass(frozen=True)
class ProjectConfig:
    operator: OperatorConfig
    environments: Dict[str, Environment]
    teams: Dict[str, Team]
    policies: PolicyConfig

    def environment(self, name: str) -> Environment:
        try:
            return self.environments[name]
        except KeyError as exc:
            known = ", ".join(sorted(self.environments))
            raise ValueError(f"unknown environment '{name}'. Known environments: {known}") from exc

    def team(self, name: str) -> Team:
        try:
            return self.teams[name]
        except KeyError as exc:
            known = ", ".join(sorted(self.teams))
            raise ValueError(f"unknown team '{name}'. Known teams: {known}") from exc


def load_config(path: Path = Path(DEFAULT_CONFIG_PATH)) -> ProjectConfig:
    if not path.exists():
        raise FileNotFoundError(f"config file not found: {path}")

    raw = yaml.safe_load(path.read_text()) or {}
    operator_raw = _mapping(raw.get("operator"), "operator")
    environments_raw = _mapping(raw.get("environments"), "environments")
    teams_raw = _mapping(raw.get("teams"), "teams")
    policies_raw = _mapping(raw.get("policies", {}), "policies")

    operator = OperatorConfig(
        namespace=str(operator_raw.get("namespace", "observability")),
        instance_selector={
            str(k): str(v)
            for k, v in _mapping(operator_raw.get("instanceSelector"), "operator.instanceSelector").items()
        },
    )
    if not operator.instance_selector:
        raise ValueError("operator.instanceSelector must contain at least one label")

    environments = {
        str(name): Environment(
            name=str(name),
            grafana_url=str(_required(env_raw, "grafanaUrl", f"environments.{name}")),
            token_env=str(_required(env_raw, "tokenEnv", f"environments.{name}")),
        )
        for name, env_raw in environments_raw.items()
    }
    teams = {
        str(name): Team(
            name=str(name),
            owner=str(_required(team_raw, "owner", f"teams.{name}")),
            folder=str(_required(team_raw, "folder", f"teams.{name}")),
        )
        for name, team_raw in teams_raw.items()
    }

    return ProjectConfig(
        operator=operator,
        environments=environments,
        teams=teams,
        policies=PolicyConfig(
            allowed_datasources=[str(item) for item in policies_raw.get("allowedDatasources", [])],
            forbidden_literals=[str(item) for item in policies_raw.get("forbiddenLiterals", [])],
            min_refresh_seconds=int(policies_raw.get("minRefreshSeconds", 30)),
        ),
    )


def _mapping(value: Optional[Any], name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping")
    return value


def _required(value: Any, key: str, parent: str) -> Any:
    mapping = _mapping(value, parent)
    if key not in mapping or mapping[key] in (None, ""):
        raise ValueError(f"{parent}.{key} is required")
    return mapping[key]

