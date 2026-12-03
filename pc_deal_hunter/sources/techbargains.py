"""Adapter for the TechBargains RSS feed (Ziff Davis).

Why this feed: robots.txt only disallows /outbound/, and the feed is published
for readers (ttl 15 min). It carries ~600 recent tech deals, each with the store
name (<vendorname>, e.g. "Newegg", "Micro Center") and a direct store link.

Limits: price is parsed from the title (unverified); no stock info, so
availability is UNKNOWN. The feed is large (~800 KB), so poll it at most every
15 minutes (the workflow runs it on alternate checks).
"""
from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from pc_deal_hunter.http import fetch_html
from pc_deal_hunter.models import Availability, Product
from pc_deal_hunter.sources.feedutil import clean_url, title_price

SOURCE = "techbargains"
FEED_URL = "https://www.techbargains.com/rss.xml"
MIN_INTERVAL_MINUTES = 15  # the feed's own <ttl>


def parse_feed(xml_text: str) -> list[Product]:
    root = ET.fromstring(xml_text)
    observed_at = datetime.now(timezone.utc)
    products = []
    for item in root.iterfind("./channel/item"):
        # Titles are HTML-escaped inside CDATA ("&amp;"), so unescape them once.
        title = html.unescape(item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        products.append(
            Product(
                name=title,
                price=title_price(title),
                currency="USD",
                availability=Availability.UNKNOWN,
                url=clean_url(link),
                source=SOURCE,
                observed_at=observed_at,
                price_verified=False,
                retailer=(item.findtext("vendorname") or "").strip() or None,
            )
        )
    return products


def scrape(url: str = FEED_URL) -> list[Product]:
    return parse_feed(fetch_html(url))
