"""Adapter for the Slickdeals Frontpage RSS feed (Slickdeals' own public feed).

Why this feed: Reddit's robots.txt disallows all automated access, and Slickdeals'
robots.txt disallows its search-RSS URLs, but this published frontpage feed is
not disallowed. It holds the ~25 newest frontpage deals; we filter by search terms.

Limits: prices come from deal titles (unverified, may be expired or need a coupon);
the feed says nothing reliable about stock, so availability is UNKNOWN.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit, urlunsplit

from pc_deal_hunter.http import fetch_html
from pc_deal_hunter.models import Availability, Product

SOURCE = "slickdeals"
FEED_URL = "https://feeds.feedburner.com/SlickdealsnetFP"
MIN_INTERVAL_MINUTES = 5  # feed refreshes every few minutes; don't hammer it

_DOLLARS = re.compile(r"\$\s?(\d[\d,]*(?:\.\d{1,2})?)")


def parse_title_price(title: str) -> Decimal | None:
    m = _DOLLARS.search(title)
    if not m:
        return None
    try:
        return Decimal(m.group(1).replace(",", ""))
    except InvalidOperation:
        return None


def _clean_url(url: str) -> str:
    # Drop tracking query params (utm_*) so the same deal always has the same key.
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def parse_feed(xml_text: str) -> list[Product]:
    root = ET.fromstring(xml_text)
    observed_at = datetime.now(timezone.utc)
    products = []
    for item in root.iterfind("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        products.append(
            Product(
                name=title,
                price=parse_title_price(title),
                currency="USD",
                availability=Availability.UNKNOWN,
                url=_clean_url(link),
                source=SOURCE,
                observed_at=observed_at,
                price_verified=False,
            )
        )
    return products


def scrape(url: str = FEED_URL) -> list[Product]:
    return parse_feed(fetch_html(url))
