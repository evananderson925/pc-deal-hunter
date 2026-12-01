"""Adapter for https://books.toscrape.com/ (a practice site built for scraping).

Practice only: this is not part of the real gaming PC monitoring.
Parsing is a pure function (HTML in, Products out) so it can be tested
offline against fixtures, and so real retailer adapters can copy the shape.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from pc_deal_hunter.http import fetch_html
from pc_deal_hunter.models import Availability, Product

SOURCE = "books_toscrape"
BASE_URL = "https://books.toscrape.com/"

_CURRENCY_SYMBOLS = {"£": "GBP", "$": "USD", "€": "EUR"}


def parse_price(text: str | None) -> tuple[Decimal | None, str | None]:
    if not text:
        return None, None
    text = text.strip()
    currency = next((code for sym, code in _CURRENCY_SYMBOLS.items() if sym in text), None)
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    if not match:
        return None, currency
    try:
        return Decimal(match.group().replace(",", "")), currency
    except InvalidOperation:
        return None, currency


def parse_availability(text: str | None) -> Availability:
    t = " ".join((text or "").lower().split())
    if "out of stock" in t:
        return Availability.OUT_OF_STOCK
    if "in stock" in t:
        return Availability.IN_STOCK
    return Availability.UNKNOWN


def parse_listing(html: str, page_url: str = BASE_URL) -> list[Product]:
    soup = BeautifulSoup(html, "html.parser")
    observed_at = datetime.now(timezone.utc)
    products: list[Product] = []
    for pod in soup.select("article.product_pod"):
        link = pod.select_one("h3 a")
        if link is None:
            continue  # malformed card: skip rather than invent data
        # The visible text is truncated ("A Light in the ..."); the title attribute has the full name.
        name = (link.get("title") or link.get_text()).strip()
        price_el = pod.select_one(".price_color")
        price, currency = parse_price(price_el.get_text() if price_el else None)
        avail_el = pod.select_one(".availability")
        products.append(
            Product(
                name=name,
                price=price,
                currency=currency,
                availability=parse_availability(avail_el.get_text() if avail_el else None),
                url=urljoin(page_url, link.get("href", "")),
                source=SOURCE,
                observed_at=observed_at,
            )
        )
    return products


def scrape(url: str = BASE_URL) -> list[Product]:
    return parse_listing(fetch_html(url), page_url=url)
