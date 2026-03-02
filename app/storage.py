"""Persistent storage for cached events."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Any

from app.config import CACHE_PATH, DATA_DIR


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_cache() -> dict[str, Any]:
    ensure_data_dir()
    if not CACHE_PATH.exists():
        return {}
    with CACHE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_cache(payload: dict[str, Any]) -> None:
    ensure_data_dir()
    with CACHE_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2)


def is_cache_stale(cache: dict[str, Any], hours: int) -> bool:
    last_refresh = cache.get("last_refresh")
    if not last_refresh:
        return True

    try:
        refreshed_at = datetime.fromisoformat(last_refresh)
    except ValueError:
        return True

    age = datetime.utcnow() - refreshed_at
    return age > timedelta(hours=hours)
