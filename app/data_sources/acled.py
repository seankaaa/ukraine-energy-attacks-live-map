"""ACLED API integration for energy-related conflict events in Ukraine."""

from __future__ import annotations

from datetime import date
import json
from http import cookiejar
from typing import Any
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from app.config import DEFAULT_START_DATE, SETTINGS
from app.utils import normalize_iso_date, safe_float, safe_int

LOGIN_URL = "https://acleddata.com/user/login?_format=json"
READ_URL = "https://acleddata.com/api/acled/read"

ENERGY_KEYWORDS = {
    "energy",
    "power",
    "electric",
    "electricity",
    "substation",
    "grid",
    "transformer",
    "transmission",
    "thermal power plant",
    "hydropower",
    "gas pipeline",
    "distribution network",
}


class ACLEDError(RuntimeError):
    """Raised when ACLED fetch fails."""


def _request_json(url: str, *, method: str = "GET", data: bytes | None = None, headers: dict[str, str] | None = None, opener=None) -> Any:
    req = Request(url=url, method=method, data=data, headers=headers or {})
    if opener is None:
        with urlopen(req, timeout=SETTINGS.request_timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    with opener.open(req, timeout=SETTINGS.request_timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _extract_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]

    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return [row for row in data if isinstance(row, dict)]

        # Some API variants return rows directly keyed by index.
        if all(isinstance(key, str) and key.isdigit() for key in payload.keys()):
            rows: list[dict[str, Any]] = []
            for _, value in sorted(payload.items(), key=lambda item: int(item[0])):
                if isinstance(value, dict):
                    rows.append(value)
            return rows

    return []


def _login_session(email: str, password: str):
    cookie_jar = cookiejar.CookieJar()
    opener = build_opener(HTTPCookieProcessor(cookie_jar))

    payload = json.dumps({"name": email, "pass": password}).encode("utf-8")
    _request_json(
        LOGIN_URL,
        method="POST",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        opener=opener,
    )
    return opener


def _looks_energy_related(event: dict[str, Any]) -> bool:
    text_fields = [
        str(event.get("tags", "")),
        str(event.get("notes", "")),
        str(event.get("sub_event_type", "")),
        str(event.get("event_type", "")),
    ]
    blob = " ".join(text_fields).lower()
    return any(term in blob for term in ENERGY_KEYWORDS)


def _normalize_event(raw: dict[str, Any]) -> dict[str, Any] | None:
    event_date = normalize_iso_date(str(raw.get("event_date", "")))
    latitude = safe_float(raw.get("latitude"))
    longitude = safe_float(raw.get("longitude"))

    if not event_date or latitude is None or longitude is None:
        return None

    return {
        "event_id": str(raw.get("event_id_cnty") or raw.get("event_id_no_cnty") or raw.get("event_id") or ""),
        "event_date": event_date,
        "year": safe_int(raw.get("year"), default=int(event_date[:4])),
        "country": str(raw.get("country", "")),
        "admin1": str(raw.get("admin1", "")),
        "admin2": str(raw.get("admin2", "")),
        "location": str(raw.get("location", "")),
        "latitude": latitude,
        "longitude": longitude,
        "event_type": str(raw.get("event_type", "")),
        "sub_event_type": str(raw.get("sub_event_type", "")),
        "actor1": str(raw.get("actor1", "")),
        "actor2": str(raw.get("actor2", "")),
        "fatalities": safe_int(raw.get("fatalities"), default=0),
        "tags": str(raw.get("tags", "")),
        "notes": str(raw.get("notes", "")),
        "source": "acled",
    }


def _build_base_params(start_date: str, end_date: str) -> dict[str, str]:
    return {
        "country": "Ukraine",
        "country_where": "=",
        "disorder_type": "Political violence",
        "disorder_type_where": "=",
        "event_date": f"{start_date}|{end_date}",
        "event_date_where": "BETWEEN",
        "tags": "energy",
        "tags_where": "LIKE",
        "fields": ",".join(
            [
                "event_id_cnty",
                "event_id_no_cnty",
                "event_date",
                "year",
                "country",
                "admin1",
                "admin2",
                "location",
                "latitude",
                "longitude",
                "event_type",
                "sub_event_type",
                "actor1",
                "actor2",
                "fatalities",
                "tags",
                "notes",
            ]
        ),
    }


def _fetch_page(params: dict[str, str], opener=None) -> list[dict[str, Any]]:
    url = f"{READ_URL}?{urlencode(params)}"
    payload = _request_json(url, opener=opener)
    return _extract_rows(payload)


def fetch_energy_events(start: date | None = None, end: date | None = None) -> list[dict[str, Any]]:
    """Fetch ACLED events with energy-related filters and normalize output."""
    end_date = (end or date.today()).isoformat()
    start_date = (start or DEFAULT_START_DATE).isoformat()

    base = _build_base_params(start_date, end_date)

    opener = None
    if SETTINGS.acled_email and SETTINGS.acled_password:
        try:
            opener = _login_session(SETTINGS.acled_email, SETTINGS.acled_password)
        except Exception as exc:  # pragma: no cover - depends on external service
            raise ACLEDError(f"ACLED login failed: {exc}") from exc

    if opener is None and not (SETTINGS.acled_api_key and SETTINGS.acled_email):
        raise ACLEDError("ACLED credentials are not configured.")

    all_rows: list[dict[str, Any]] = []

    for page in range(1, SETTINGS.max_pages + 1):
        params = dict(base)
        params["limit"] = str(SETTINGS.page_size)
        params["page"] = str(page)

        if opener is None:
            params["key"] = SETTINGS.acled_api_key
            params["email"] = SETTINGS.acled_email

        try:
            rows = _fetch_page(params, opener=opener)
        except Exception as exc:  # pragma: no cover - external I/O
            raise ACLEDError(f"ACLED fetch failed on page {page}: {exc}") from exc

        if not rows:
            break

        all_rows.extend(rows)
        if len(rows) < SETTINGS.page_size:
            break

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for raw in all_rows:
        if not _looks_energy_related(raw):
            continue
        parsed = _normalize_event(raw)
        if not parsed:
            continue

        event_id = parsed.get("event_id") or f"{parsed['event_date']}::{parsed['location']}::{parsed['latitude']}::{parsed['longitude']}"
        if event_id in seen_ids:
            continue
        seen_ids.add(event_id)

        parsed["event_id"] = event_id
        normalized.append(parsed)

    normalized.sort(key=lambda row: row["event_date"])
    return normalized
