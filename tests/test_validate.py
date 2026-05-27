from __future__ import annotations

from pathlib import Path

from grafana_dash.normalize import normalize_dashboard
from grafana_dash.render import write_dashboard_resource
from grafana_dash.validate import check_render_deterministic, validate_repository


def test_validate_repository_passes_for_generated_dashboard(config, repo: Path, monkeypatch):
    monkeypatch.chdir(repo)
    dashboard = normalize_dashboard(
        {
            "id": 1,
            "uid": "checkout",
            "title": "Checkout",
            "refresh": "1m",
            "panels": [
                {
                    "datasource": {"uid": "${DS_PROMETHEUS}"},
                    "targets": [{"expr": "up"}],
                }
            ],
        }
    )
    write_dashboard_resource(
        dashboard=dashboard,
        config=config,
        team_name="platform",
        dashboard_name="checkout",
    )

    assert validate_repository(config, repo) == []
    assert check_render_deterministic(config, repo) == []


def test_validate_repository_finds_duplicate_uids(config, repo: Path, monkeypatch):
    monkeypatch.chdir(repo)
    dashboard = {
        "uid": "same",
        "title": "One",
        "refresh": "1m",
        "panels": [{"datasource": {"uid": "${DS_PROMETHEUS}"}, "targets": [{"expr": "up"}]}],
    }
    write_dashboard_resource(
        dashboard=dashboard,
        config=config,
        team_name="platform",
        dashboard_name="one",
    )
    write_dashboard_resource(
        dashboard={**dashboard, "title": "Two"},
        config=config,
        team_name="platform",
        dashboard_name="two",
    )

    issues = validate_repository(config, repo)

    assert any("duplicate dashboard uid" in issue.message for issue in issues)


def test_validate_repository_blocks_forbidden_literal(config, repo: Path, monkeypatch):
    monkeypatch.chdir(repo)
    dashboard = {
        "uid": "bad",
        "title": "Bad",
        "refresh": "1m",
        "panels": [
            {
                "datasource": {"uid": "${DS_PROMETHEUS}"},
                "targets": [{"expr": 'up{instance="localhost"}'}],
            }
        ],
    }
    write_dashboard_resource(
        dashboard=dashboard,
        config=config,
        team_name="platform",
        dashboard_name="bad",
    )

    issues = validate_repository(config, repo)

    assert any("forbidden literal" in issue.message for issue in issues)
