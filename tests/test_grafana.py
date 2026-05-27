from __future__ import annotations

import pytest

from grafana_dash.grafana import parse_dashboard_response


def test_parse_dashboard_response_extracts_dashboard_and_folder():
    exported = parse_dashboard_response(
        {
            "dashboard": {"uid": "api", "title": "API", "panels": []},
            "meta": {"folderTitle": "Platform"},
        }
    )

    assert exported.dashboard["uid"] == "api"
    assert exported.folder == "Platform"


def test_parse_dashboard_response_requires_dashboard_object():
    with pytest.raises(ValueError):
        parse_dashboard_response({"meta": {}})

