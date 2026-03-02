"""Core application service logic."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from typing import Any

from app.config import DEFAULT_START_DATE, SETTINGS
from app.data_sources.acled import ACLEDError, fetch_energy_events
from app.data_sources.sample import load_sample_events
from app.storage import is_cache_stale, load_cache, save_cache
from app.utils import normalize_iso_date


def _iso_today() -> str:
    return date.today().isoformat()


def _apply_filters(
    events: list[dict[str, Any]],
    *,
    start_date: str | None,
    end_date: str | None,
    admin1: str | None,
    text: str | None,
) -> list[dict[str, Any]]:
    start = normalize_iso_date(start_date) or DEFAULT_START_DATE.isoformat()
    end = normalize_iso_date(end_date) or _iso_today()

    admin1_lower = (admin1 or "").strip().lower()
    text_lower = (text or "").strip().lower()

    filtered: list[dict[str, Any]] = []
    for event in events:
        event_date = str(event.get("event_date", ""))
        if event_date < start or event_date > end:
            continue

        if admin1_lower and str(event.get("admin1", "")).lower() != admin1_lower:
            continue

        if text_lower:
            searchable = " ".join(
                [
                    str(event.get("location", "")),
                    str(event.get("admin1", "")),
                    str(event.get("event_type", "")),
                    str(event.get("sub_event_type", "")),
                    str(event.get("actor1", "")),
                    str(event.get("actor2", "")),
                    str(event.get("notes", "")),
                    str(event.get("tags", "")),
                ]
            ).lower()
            if text_lower not in searchable:
                continue

        filtered.append(event)

    return filtered


def _monthly_counts(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    monthly = Counter(event["event_date"][:7] for event in events)
    return [
        {"month": month, "count": count}
        for month, count in sorted(monthly.items())
    ]


def _summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    if not events:
        return {
            "total_events": 0,
            "total_fatalities": 0,
            "first_event": None,
            "last_event": None,
            "top_regions": [],
            "monthly_counts": [],
        }

    region_counts = Counter(str(item.get("admin1", "Unknown")) for item in events)

    return {
        "total_events": len(events),
        "total_fatalities": sum(int(item.get("fatalities", 0)) for item in events),
        "first_event": events[0].get("event_date"),
        "last_event": events[-1].get("event_date"),
        "top_regions": [
            {"admin1": name, "count": count}
            for name, count in region_counts.most_common(5)
        ],
        "monthly_counts": _monthly_counts(events),
    }


def refresh(force: bool = False) -> dict[str, Any]:
    """Refresh cached events from ACLED, falling back to sample data."""
    cache = load_cache()

    if cache and not force and not is_cache_stale(cache, SETTINGS.cache_refresh_hours):
        return {
            "status": "cached",
            "source": cache.get("source", "unknown"),
            "event_count": len(cache.get("events", [])),
            "last_refresh": cache.get("last_refresh"),
        }

    source = "acled"
    error = ""

    try:
        events = fetch_energy_events()
        if not events:
            raise ACLEDError("No events returned from ACLED query.")
    except Exception as exc:
        source = "sample"
        error = str(exc)
        events = load_sample_events()

    payload = {
        "source": source,
        "error": error,
        "last_refresh": datetime.utcnow().isoformat(),
        "date_range": {
            "start": DEFAULT_START_DATE.isoformat(),
            "end": _iso_today(),
        },
        "events": events,
    }
    save_cache(payload)

    return {
        "status": "refreshed",
        "source": source,
        "event_count": len(events),
        "error": error,
        "last_refresh": payload["last_refresh"],
    }


def ensure_cache() -> None:
    cache = load_cache()
    if not cache:
        refresh(force=True)


def get_status() -> dict[str, Any]:
    cache = load_cache()
    if not cache:
        return {
            "status": "empty",
            "source": None,
            "event_count": 0,
            "last_refresh": None,
            "error": None,
        }

    return {
        "status": "ready",
        "source": cache.get("source"),
        "event_count": len(cache.get("events", [])),
        "last_refresh": cache.get("last_refresh"),
        "error": cache.get("error") or None,
    }


def get_events(
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    admin1: str | None = None,
    text: str | None = None,
) -> dict[str, Any]:
    cache = load_cache()
    events = list(cache.get("events", []))

    filtered = _apply_filters(
        events,
        start_date=start_date,
        end_date=end_date,
        admin1=admin1,
        text=text,
    )

    regions = sorted({str(event.get("admin1", "")).strip() for event in events if event.get("admin1")})

    return {
        "events": filtered,
        "total": len(filtered),
        "available_regions": regions,
        "source": cache.get("source"),
        "last_refresh": cache.get("last_refresh"),
    }


def get_summary(
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    admin1: str | None = None,
    text: str | None = None,
) -> dict[str, Any]:
    payload = get_events(
        start_date=start_date,
        end_date=end_date,
        admin1=admin1,
        text=text,
    )
    summary = _summary(payload["events"])
    summary["source"] = payload.get("source")
    summary["last_refresh"] = payload.get("last_refresh")
    return summary
