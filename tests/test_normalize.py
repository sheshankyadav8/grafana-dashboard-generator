from __future__ import annotations

from grafana_dash.normalize import normalize_dashboard, sanitize_name


def test_normalize_removes_volatile_fields():
    dashboard = {
        "id": 1,
        "uid": "abc",
        "title": "API",
        "version": 8,
        "iteration": 123,
        "panels": [],
    }

    normalized = normalize_dashboard(dashboard)

    assert "id" not in normalized
    assert "version" not in normalized
    assert "iteration" not in normalized
    assert normalized["uid"] == "abc"


def test_sanitize_name():
    assert sanitize_name("Platform API Latency!") == "platform-api-latency"

