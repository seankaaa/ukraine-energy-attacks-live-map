"""Runtime configuration for the map service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = ROOT_DIR / "app"
STATIC_DIR = APP_DIR / "static"
DATA_DIR = ROOT_DIR / "data"
CACHE_PATH = DATA_DIR / "events_cache.json"
SAMPLE_PATH = DATA_DIR / "sample_events.json"

DEFAULT_START_DATE = date(2022, 2, 24)


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("MAP_HOST", "127.0.0.1")
    port: int = int(os.getenv("MAP_PORT", "8080"))
    cache_refresh_hours: int = int(os.getenv("REFRESH_HOURS", "6"))
    page_size: int = int(os.getenv("ACLED_PAGE_SIZE", "1000"))
    max_pages: int = int(os.getenv("ACLED_MAX_PAGES", "80"))
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "45"))

    acled_email: str = os.getenv("ACLED_EMAIL", "")
    acled_password: str = os.getenv("ACLED_PASSWORD", "")
    acled_api_key: str = os.getenv("ACLED_API_KEY", "")


SETTINGS = Settings()
