from __future__ import annotations

from pathlib import Path


FILES = {
    "grafana-dashboard-generator.yaml": """operator:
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
    - 127.0.0.1
    - grafana-dev
  minRefreshSeconds: 30
""",
    "dashboards/base/platform/.gitkeep": "",
    "dashboards/overlays/dev/kustomization.yaml": "resources:\n  - ../../base\n",
    "dashboards/overlays/stage/kustomization.yaml": "resources:\n  - ../../base\n",
    "dashboards/overlays/prod/kustomization.yaml": "resources:\n  - ../../base\n",
    "argocd/applications/grafana-dashboards.yaml": """apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: grafana-dashboards
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/YOUR_ORG/YOUR_REPO.git
    targetRevision: main
    path: dashboards/overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: observability
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
""",
    ".github/workflows/validate.yml": """name: validate dashboards

on:
  pull_request:
  push:
    branches: [main]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -e ".[dev]"
      - run: pytest
      - run: grafana-dash validate
      - run: grafana-dash render --check
""",
}


def init_project(root: Path = Path("."), force: bool = False) -> list[Path]:
    written: list[Path] = []
    for relative_path, content in FILES.items():
        path = root / relative_path
        if path.exists() and not force:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        written.append(path)
    return written

