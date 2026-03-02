#!/usr/bin/env python3
"""Manual data refresh script."""

from __future__ import annotations

from app.service import refresh


if __name__ == "__main__":
    result = refresh(force=True)
    print(result)
