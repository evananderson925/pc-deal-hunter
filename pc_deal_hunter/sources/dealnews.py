"""Adapter for DealNews' public RSS feed, Computers category.

Why this feed: Newegg and Micro Center sit behind a Cloudflare bot check that
blocks GitHub Actions (we don't bypass those), and Reddit's robots.txt disallows
all bots. DealNews' robots.txt allows its feeds (Crawl-delay 2s; we poll every
~10 min). Editors post deals from Newegg, Micro Center, Best Buy, Walmart etc.,
and each item names the store and has a structured price field.

Limits: price is DealNews' editorial price (unverified, may need a coupon or
have expired); stock is not reported, so availability is UNKNOWN.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from pc_deal_hunter.http import fetch_html
from pc_deal_hunter.models import Availability, Product
from pc_deal_hunter.sources.feedutil import clean_url, title_price, to_decimal

SOURCE = "dealnews"
FEED_URL = "https://www.dealnews.com/c39/Computers/?rss=1"
MIN_INTERVAL_MINUTES = 5
_NS = {"dn": "https://www.dealnews.com/ns/rss/1.0.htm"}


def parse_feed(xml_text: str) -> list[Product]:
    root = ET.fromstring(xml_text)
    observed_at = datetime.now(timezone.utc)
    products = []
    for item in root.iterfind("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        price_el = item.find("dn:price", _NS)
        price = None
        if price_el is not None and price_el.get("currency", "USD") == "USD":
            price = to_decimal(price_el.text)
        retailer = (item.findtext("dn:retailer", namespaces=_NS) or "").strip() or None
        products.append(
            Product(
                name=title,
                price=price if price is not None else title_price(title),
                currency="USD",
                availability=Availability.UNKNOWN,
                url=clean_url(link),
                source=SOURCE,
                observed_at=observed_at,
                price_verified=False,
                retailer=retailer,
            )
        )
    return products


def scrape(url: str = FEED_URL) -> list[Product]:
    return parse_feed(fetch_html(url))
