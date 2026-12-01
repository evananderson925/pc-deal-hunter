"""Run with:  python -m pc_deal_hunter [URL]"""
from __future__ import annotations

import sys

from pc_deal_hunter.http import FetchError
from pc_deal_hunter.models import Product
from pc_deal_hunter.sources import books_toscrape

_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€"}


def format_table(products: list[Product]) -> str:
    rows = []
    for p in products:
        price = "N/A" if p.price is None else f"{_SYMBOLS.get(p.currency or '', '')}{p.price:.2f}"
        name = p.name if len(p.name) <= 50 else p.name[:47] + "..."
        rows.append(f"{name:<50}  {price:>9}  {p.availability.value}")
    header = f"{'Product':<50}  {'Price':>9}  Availability"
    return "\n".join([header, "-" * len(header) + "-" * 4, *rows])


def main(argv: list[str]) -> int:
    url = argv[1] if len(argv) > 1 else books_toscrape.BASE_URL
    try:
        products = books_toscrape.scrape(url)
    except FetchError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Availability is UNKNOWN (request failed), not out of stock.", file=sys.stderr)
        return 1
    print(format_table(products))
    if products:
        print(f"\n{len(products)} products from {url} at {products[0].observed_at:%Y-%m-%d %H:%M:%S} UTC")
    else:
        print("\nNo products found: the page layout may have changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
