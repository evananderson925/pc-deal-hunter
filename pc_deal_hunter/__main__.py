"""Run with:  python -m pc_deal_hunter [--url URL] [--max-price N] [--dry-run] [--limit N]"""
from __future__ import annotations

import argparse
import sys
from decimal import Decimal, InvalidOperation

from pc_deal_hunter.config import load_env
from pc_deal_hunter.http import FetchError
from pc_deal_hunter.models import Product
from pc_deal_hunter.notify import NotifyError, format_alert, get_webhook_url, meets_threshold, send_discord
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


def _decimal(value: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"not a number: {value}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="pc_deal_hunter")
    p.add_argument("--url", default=books_toscrape.BASE_URL, help="listing page to scrape")
    p.add_argument("--max-price", type=_decimal, help="alert on products at or below this price")
    p.add_argument("--dry-run", action="store_true", help="print alerts instead of sending to Discord")
    p.add_argument("--limit", type=int, default=5, help="max alerts per run (default 5)")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        products = books_toscrape.scrape(args.url)
    except FetchError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Availability is UNKNOWN (request failed), not out of stock.", file=sys.stderr)
        return 1
    print(format_table(products))
    if not products:
        print("\nNo products found: the page layout may have changed.")
        return 0
    print(f"\n{len(products)} products from {args.url} at {products[0].observed_at:%Y-%m-%d %H:%M:%S} UTC")

    if args.max_price is None:
        return 0
    deals = [p for p in products if meets_threshold(p, args.max_price)][: args.limit]
    print(f"\n{len(deals)} product(s) at or below {args.max_price} (showing up to {args.limit}).")
    if not deals:
        return 0
    if args.dry_run:
        for d in deals:
            print("\n--- dry run: would send ---\n" + format_alert(d, args.max_price))
        return 0
    load_env()
    try:
        url = get_webhook_url()
        for d in deals:
            send_discord(format_alert(d, args.max_price), url)
    except NotifyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Sent {len(deals)} Discord alert(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
