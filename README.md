# Ukraine Energy Attacks Live Map

Interactive map for reported energy-sector attack events in Ukraine from **2022-02-24** to present day.

## Features

- Live refresh pipeline for ACLED events (Ukraine + energy-related filters)
- Map + timeline filters (date range and region)
- Monthly trend bars and key metrics
- Local cache so the app stays usable between API refreshes
- Fallback demo dataset when API credentials are not configured

## Data source

Primary source integration:

- ACLED API (`/api/acled/read`) with date-bounded queries and pagination

This repository does not bundle ACLED proprietary full datasets. It fetches from your account at runtime.

## Run locally

```bash
cd ukraine-energy-attacks-live-map
python3 server.py
```

Then open: `http://localhost:8080`

## Configure live refresh

Set environment variables before starting the server:

```bash
export ACLED_EMAIL="you@example.com"
export ACLED_PASSWORD="your_password"
# Optional legacy mode support:
# export ACLED_API_KEY="your_api_key"
```

The backend refreshes automatically when cache is stale (default 6 hours), and you can trigger manual refresh from the UI.

## API endpoints

- `GET /api/status`
- `GET /api/events?from=2022-02-24&to=2026-03-02&admin1=Kyiv`
- `GET /api/summary?from=2022-02-24&to=2026-03-02`
- `POST /api/refresh`

## Notes

- Event locations are point references from source reporting and may not represent exact infrastructure coordinates.
- If ACLED credentials are missing, the app loads a small demonstration dataset.

## License

MIT
