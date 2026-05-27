from __future__ import annotations

from pathlib import Path

import pytest

from grafana_dash.config import load_config


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    (tmp_path / "grafana-dashboard-generator.yaml").write_text(
        """operator:
  namespace: observability
  instanceSelector:
    dashboards: grafana
environments:
  dev:
    grafanaUrl: https://grafana-dev.example.com
    tokenEnv: GRAFANA_DEV_TOKEN
teams:
  platform:
    owner: platform-sre@example.com
    folder: Platform
policies:
  allowedDatasources:
    - '${DS_PROMETHEUS}'
    - Prometheus
  forbiddenLiterals:
    - localhost
    - grafana-dev
  minRefreshSeconds: 30
"""
    )
    return tmp_path


@pytest.fixture()
def config(repo: Path):
    return load_config(repo / "grafana-dashboard-generator.yaml")

