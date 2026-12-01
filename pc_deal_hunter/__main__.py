"""Run with:  python -m pc_deal_hunter [--url URL] [--max-price N] [--dry-run] [--limit N] [--every MIN]"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pc_deal_hunter.config import load_env
from pc_deal_hunter.http import FetchError
from pc_deal_hunter.models import Product
from pc_deal_hunter.notify import NotifyError, format_alert, get_webhook_url, send_discord
from pc_deal_hunter.sources import books_toscrape
from pc_deal_hunter.state import DEFAULT_STATE_PATH, AlertState, decide_alert

_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€"}
MIN_INTERVAL_MINUTES = 1  # be polite to sources


def log(msg: str, err: bool = False) -> None:
    print(f"[{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC] {msg}", file=sys.stderr if err else sys.stdout)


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
    p.add_argument("--dry-run", action="store_true", help="print alerts instead of sending (state is not saved)")
    p.add_argument("--limit", type=int, default=5, help="max alerts per check (default 5); the rest wait for the next check")
    p.add_argument("--every", type=float, metavar="MINUTES", help="repeat the check every N minutes (Ctrl+C to stop)")
    p.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH, help="alert-state file (default .state/alerts.json)")
    p.add_argument("--quiet", action="store_true", help="don't print the product table")
    return p.parse_args(argv)


def run_once(args: argparse.Namespace, scrape=books_toscrape.scrape, send=send_discord) -> int:
    """One check. Returns 0 ok, 1 fetch failed, 2 notify failed."""
    try:
        products = scrape(args.url)
    except FetchError as exc:
        # Monitoring error, NOT a stock change: state is left untouched.
        log(f"ERROR: {exc} (availability unknown; state unchanged)", err=True)
        return 1
    if not args.quiet:
        print(format_table(products))
    log(f"Checked {args.url}: {len(products)} products")
    if not products:
        log("No products found: the page layout may have changed.", err=True)
        return 0
    if args.max_price is None:
        return 0

    state = AlertState(args.state)
    to_send: list[tuple[Product, str]] = []
    for p in products:
        reason = decide_alert(p, state.get(p.url), args.max_price)
        if reason is None:
            state.record(p, args.max_price)  # remember non-alerts too (e.g. went back over threshold)
        elif len(to_send) < args.limit:
            to_send.append((p, reason))
        # else: over the limit; leave state alone so it alerts next check

    log(f"{len(to_send)} new alert(s) at or below {args.max_price}")
    if args.dry_run:
        for p, reason in to_send:
            print("\n--- dry run: would send ---\n" + format_alert(p, args.max_price, reason))
        return 0

    code = 0
    if to_send:
        load_env()
        try:
            url = get_webhook_url()
            for p, reason in to_send:
                send(format_alert(p, args.max_price, reason), url)
                state.record(p, args.max_price)  # only after a successful send
        except NotifyError as exc:
            log(f"ERROR: {exc} (unsent alerts will retry next check)", err=True)
            code = 2
    state.save()
    if to_send and code == 0:
        log(f"Sent {len(to_send)} Discord alert(s).")
    return code


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.every is None:
        return run_once(args)
    minutes = max(args.every, MIN_INTERVAL_MINUTES)
    log(f"Monitoring every {minutes:g} min. Press Ctrl+C to stop.")
    try:
        while True:
            run_once(args)  # errors are logged; keep monitoring
            time.sleep(minutes * 60)
    except KeyboardInterrupt:
        log("Stopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
