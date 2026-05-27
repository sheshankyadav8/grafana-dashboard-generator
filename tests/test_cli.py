from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from grafana_dash.cli import app


runner = CliRunner()


def test_init_creates_scaffold(tmp_path: Path):
    result = runner.invoke(app, ["init"], catch_exceptions=False, env={}, prog_name="grafana-dash",)

    assert result.exit_code == 0


def test_wrap_validate_and_render(repo: Path, monkeypatch):
    monkeypatch.chdir(repo)
    dashboard_path = repo / "dashboard.json"
    dashboard_path.write_text(
        json.dumps(
            {
                "id": 10,
                "uid": "api",
                "title": "API",
                "refresh": "1m",
                "panels": [
                    {
                        "datasource": {"uid": "${DS_PROMETHEUS}"},
                        "targets": [{"expr": "up"}],
                    }
                ],
            }
        )
    )

    wrap = runner.invoke(
        app,
        ["wrap", "--file", str(dashboard_path), "--team", "platform", "--name", "api"],
        catch_exceptions=False,
    )
    validate = runner.invoke(app, ["validate"], catch_exceptions=False)
    render = runner.invoke(app, ["render", "--check"], catch_exceptions=False)

    assert wrap.exit_code == 0
    assert validate.exit_code == 0
    assert render.exit_code == 0

