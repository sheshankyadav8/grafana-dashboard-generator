from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict


VOLATILE_TOP_LEVEL_FIELDS = {
    "id",
    "version",
    "iteration",
}


def normalize_dashboard(dashboard: Dict[str, Any]) -> Dict[str, Any]:
    normalized = copy.deepcopy(dashboard)
    for field in VOLATILE_TOP_LEVEL_FIELDS:
        normalized.pop(field, None)

    normalized.setdefault("schemaVersion", 39)
    normalized.setdefault("timezone", "browser")
    normalized.setdefault("panels", [])
    return _sort_object(normalized)


def dashboard_json_block(dashboard: Dict[str, Any]) -> str:
    return json.dumps(normalize_dashboard(dashboard), indent=2, sort_keys=True) + "\n"


def sanitize_name(value: str) -> str:
    sanitized = re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-")
    sanitized = re.sub(r"-+", "-", sanitized)
    if not sanitized:
        raise ValueError("name must contain at least one alphanumeric character")
    return sanitized[:63].rstrip("-")


def _sort_object(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _sort_object(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sort_object(item) for item in value]
    return value

