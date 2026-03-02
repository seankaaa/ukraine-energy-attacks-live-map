"""Fallback sample events loader."""

from __future__ import annotations

import json
from typing import Any

from app.config import SAMPLE_PATH


def load_sample_events() -> list[dict[str, Any]]:
    if not SAMPLE_PATH.exists():
        return []
    with SAMPLE_PATH.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    if isinstance(payload, dict):
        return list(payload.get("events", []))
    if isinstance(payload, list):
        return payload
    return []
