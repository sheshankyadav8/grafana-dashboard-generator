# grafana-dashboard-generator

Promote Grafana dashboards from lower environments to production through GitHub PR review, CI validation, ArgoCD, and Grafana Operator.

This project is intentionally not a replacement for Grafana Foundation SDK, Grafana Operator, or ArgoCD. It is an opinionated workflow tool for teams that design dashboards in a lower Grafana instance, commit reviewed dashboard artifacts to Git, and let ArgoCD sync production.

## What it does

- Exports dashboard JSON from a lower Grafana instance by UID.
- Wraps existing dashboard JSON files into Grafana Operator `GrafanaDashboard` resources.
- Normalizes dashboard JSON so generated files are deterministic and reviewable.
- Validates dashboards before production promotion.
- Generates a starter GitOps layout for ArgoCD and Grafana Operator.

## Install for development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Quick start

```bash
grafana-dash init
grafana-dash wrap --file examples/dashboard.json --team platform --name api-latency
grafana-dash validate
grafana-dash render --check
```

Export from lower Grafana:

```bash
export GRAFANA_DEV_TOKEN="..."
grafana-dash export --env dev --uid api-latency --team platform --name api-latency
```

The CLI writes generated resources to:

```text
dashboards/base/<team>/<dashboard>.yaml
```

ArgoCD should sync the desired environment overlay:

```text
dashboards/overlays/prod
```

## Configuration

The project config lives at `grafana-dashboard-generator.yaml`.

```yaml
operator:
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
```

## Validation

`grafana-dash validate` blocks promotion for:

- Invalid dashboard JSON.
- Missing `uid`, `title`, or `panels`.
- Duplicate dashboard UID.
- Duplicate title in the same Grafana folder.
- Numeric dashboard `id` left from Grafana export.
- Hardcoded or unapproved datasources.
- Forbidden production literals.
- Empty panel query expressions.
- Refresh intervals below policy.
- Missing team, owner, folder, or target environment metadata.

## Architecture

See [`docs/architecture.excalidraw`](docs/architecture.excalidraw) for the editable flow diagram.

