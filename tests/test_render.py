from __future__ import annotations

import json

import yaml

from grafana_dash.normalize import normalize_dashboard
from grafana_dash.render import render_grafana_dashboard


def test_render_grafana_dashboard_cr(config):
    dashboard = normalize_dashboard(
        {
            "id": 9,
            "uid": "checkout",
            "title": "Checkout",
            "panels": [],
        }
    )

    rendered = render_grafana_dashboard(
        dashboard=dashboard,
        config=config,
        team_name="platform",
        dashboard_name="checkout",
    )
    resource = yaml.safe_load(rendered)

    assert resource["apiVersion"] == "grafana.integreatly.org/v1beta1"
    assert resource["kind"] == "GrafanaDashboard"
    assert resource["metadata"]["name"] == "platform-checkout"
    assert resource["spec"]["folder"] == "Platform"
    assert resource["spec"]["instanceSelector"]["matchLabels"] == {"dashboards": "grafana"}
    assert json.loads(resource["spec"]["json"])["uid"] == "checkout"

