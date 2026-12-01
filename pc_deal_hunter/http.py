"""Shared HTTP helper: one place for timeouts and headers."""
from __future__ import annotations

import requests

DEFAULT_TIMEOUT = 15  # seconds; never make a request without one
USER_AGENT = "pc-deal-hunter/0.1 (personal price monitor)"


class FetchError(Exception):
    """A request failed. This is a monitoring error, not a stock change."""


def fetch_html(url: str, session: requests.Session | None = None) -> str:
    s = session or requests.Session()
    try:
        resp = s.get(url, headers={"User-Agent": USER_AGENT}, timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise FetchError(f"Failed to fetch {url}: {exc}") from exc
    # requests guesses ISO-8859-1 for some pages; the site is UTF-8 (the £ sign breaks otherwise).
    resp.encoding = resp.apparent_encoding or "utf-8"
    return resp.text
