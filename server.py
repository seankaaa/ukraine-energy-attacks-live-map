#!/usr/bin/env python3
"""HTTP server for the live map application."""

from __future__ import annotations

from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import parse_qs, urlparse

from app.config import SETTINGS, STATIC_DIR
from app import service


class AppHandler(SimpleHTTPRequestHandler):
    """Serve static assets and JSON API endpoints."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _parse_query(self) -> dict[str, str]:
        parsed = urlparse(self.path)
        raw = parse_qs(parsed.query)
        return {key: values[0] for key, values in raw.items() if values}

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)

        if parsed.path == "/api/status":
            self._send_json(service.get_status())
            return

        if parsed.path == "/api/events":
            query = self._parse_query()
            payload = service.get_events(
                start_date=query.get("from"),
                end_date=query.get("to"),
                admin1=query.get("admin1"),
                text=query.get("q"),
            )
            self._send_json(payload)
            return

        if parsed.path == "/api/summary":
            query = self._parse_query()
            payload = service.get_summary(
                start_date=query.get("from"),
                end_date=query.get("to"),
                admin1=query.get("admin1"),
                text=query.get("q"),
            )
            self._send_json(payload)
            return

        if parsed.path in {"/", "/index.html"}:
            self.path = "/index.html"

        super().do_GET()

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)

        if parsed.path == "/api/refresh":
            payload = service.refresh(force=True)
            self._send_json(payload)
            return

        self._send_json(
            {"error": f"Unsupported endpoint: {parsed.path}"},
            status=HTTPStatus.NOT_FOUND,
        )


def main() -> None:
    service.ensure_cache()

    server = ThreadingHTTPServer((SETTINGS.host, SETTINGS.port), AppHandler)
    print(f"Serving on http://{SETTINGS.host}:{SETTINGS.port}")
    print("Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
