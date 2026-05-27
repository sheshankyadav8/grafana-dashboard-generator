from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from grafana_dash.config import DEFAULT_CONFIG_PATH, load_config
from grafana_dash.grafana import fetch_dashboard_by_uid
from grafana_dash.normalize import normalize_dashboard
from grafana_dash.render import write_dashboard_resource
from grafana_dash.scaffold import init_project
from grafana_dash.validate import check_render_deterministic, validate_repository


app = typer.Typer(help="Promote Grafana dashboards through GitOps and Grafana Operator.")
console = Console()


@app.command("init")
def init(
    force: bool = typer.Option(False, "--force", help="Overwrite existing scaffold files."),
) -> None:
    """Create starter config, GitOps layout, ArgoCD app, and CI workflow."""
    written = init_project(force=force)
    if not written:
        console.print("[yellow]No files written. Use --force to overwrite existing scaffold files.[/yellow]")
        return
    for path in written:
        console.print(f"[green]created[/green] {path}")


@app.command("export")
def export_dashboard(
    env: str = typer.Option(..., "--env", help="Source Grafana environment from config."),
    uid: str = typer.Option(..., "--uid", help="Dashboard UID to export from Grafana."),
    team: str = typer.Option(..., "--team", help="Team key from config."),
    name: str = typer.Option(..., "--name", help="Dashboard slug for the output file."),
    config_path: Path = typer.Option(Path(DEFAULT_CONFIG_PATH), "--config", help="Config path."),
) -> None:
    """Pull a dashboard from Grafana and render a GrafanaDashboard resource."""
    config = load_config(config_path)
    exported = fetch_dashboard_by_uid(config.environment(env), uid)
    dashboard = normalize_dashboard(exported.dashboard)
    path = write_dashboard_resource(
        dashboard=dashboard,
        config=config,
        team_name=team,
        dashboard_name=name,
        folder=exported.folder,
    )
    console.print(f"[green]wrote[/green] {path}")
    _print_next_steps(path)


@app.command("wrap")
def wrap_dashboard(
    file: Path = typer.Option(..., "--file", exists=True, readable=True, help="Dashboard JSON file."),
    team: str = typer.Option(..., "--team", help="Team key from config."),
    name: str = typer.Option(..., "--name", help="Dashboard slug for the output file."),
    folder: Optional[str] = typer.Option(None, "--folder", help="Override Grafana folder."),
    config_path: Path = typer.Option(Path(DEFAULT_CONFIG_PATH), "--config", help="Config path."),
) -> None:
    """Convert an existing dashboard JSON file into a GrafanaDashboard resource."""
    config = load_config(config_path)
    dashboard = normalize_dashboard(json.loads(file.read_text()))
    path = write_dashboard_resource(
        dashboard=dashboard,
        config=config,
        team_name=team,
        dashboard_name=name,
        folder=folder,
    )
    console.print(f"[green]wrote[/green] {path}")
    _print_next_steps(path)


@app.command("validate")
def validate(
    config_path: Path = typer.Option(Path(DEFAULT_CONFIG_PATH), "--config", help="Config path."),
) -> None:
    """Run repository validation checks."""
    config = load_config(config_path)
    issues = validate_repository(config)
    if issues:
        for issue in issues:
            console.print(f"[red]error[/red] {issue.path}: {issue.message}")
        raise typer.Exit(code=1)
    console.print("[green]validation passed[/green]")


@app.command("render")
def render(
    check: bool = typer.Option(False, "--check", help="Fail when generated files are stale."),
    config_path: Path = typer.Option(Path(DEFAULT_CONFIG_PATH), "--config", help="Config path."),
) -> None:
    """Verify generated dashboard resources are deterministic."""
    if not check:
        console.print("[yellow]Nothing to render yet. Use --check to verify generated files.[/yellow]")
        return

    config = load_config(config_path)
    issues = check_render_deterministic(config)
    if issues:
        for issue in issues:
            console.print(f"[red]error[/red] {issue.path}: {issue.message}")
        raise typer.Exit(code=1)
    console.print("[green]render check passed[/green]")


def _print_next_steps(path: Path) -> None:
    console.print()
    console.print("[bold]Next steps[/bold]")
    console.print(f"  git add {path}")
    console.print("  grafana-dash validate")
    console.print("  grafana-dash render --check")
    console.print("  git commit -m 'Add Grafana dashboard'")


if __name__ == "__main__":
    app()

