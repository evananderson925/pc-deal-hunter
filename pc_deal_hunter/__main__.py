"""Run with:  python -m pc_deal_hunter [--source books|slickdeals|dealnews|techbargains] [--max-price N] [--dry-run] [--every MIN] ..."""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pc_deal_hunter.config import load_env
from pc_deal_hunter.hardware import DEFAULT_TARGETS_PATH, detect, load_targets, target_for
from pc_deal_hunter.http import FetchError
from pc_deal_hunter.models import Product
from pc_deal_hunter.notify import NotifyError, format_alert, format_test_alert, get_webhook_url, pounce_mention, send_discord
from pc_deal_hunter.scoring import classify, confidence
from pc_deal_hunter.search_terms import DEFAULT_TERMS_PATH, filter_products, load_terms
from pc_deal_hunter.sources import books_toscrape, dealnews, slickdeals, techbargains
from pc_deal_hunter.state import DEFAULT_STATE_PATH, AlertState, decide_alert, fingerprint

_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€"}
# name -> (module, default URL, minimum check interval in minutes, filter by search terms?)
SOURCES = {
    "books": (books_toscrape, books_toscrape.BASE_URL, 1, False),
    "slickdeals": (slickdeals, slickdeals.FEED_URL, slickdeals.MIN_INTERVAL_MINUTES, True),
    "dealnews": (dealnews, dealnews.FEED_URL, dealnews.MIN_INTERVAL_MINUTES, True),
    "techbargains": (techbargains, techbargains.FEED_URL, techbargains.MIN_INTERVAL_MINUTES, True),
}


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
    p.add_argument("--source", choices=SOURCES, default="books", help="where to look (default: books practice site)")
    p.add_argument("--url", help="override the source's default URL")
    p.add_argument("--terms", type=Path, default=DEFAULT_TERMS_PATH, help="search terms file (default search_terms.txt)")
    p.add_argument("--all", action="store_true", help="don't filter by search terms (see everything in the feed)")
    p.add_argument("--max-price", type=_decimal, help="alert at or below this price (overrides targets.toml)")
    p.add_argument("--targets", type=Path, default=DEFAULT_TARGETS_PATH, help="per CPU/GPU target prices (slickdeals)")
    p.add_argument("--dry-run", action="store_true", help="print alerts instead of sending (state is not saved)")
    p.add_argument("--limit", type=int, default=5, help="max alerts per check (default 5); the rest wait for the next check")
    p.add_argument("--every", type=float, metavar="MINUTES", help="repeat the check every N minutes (Ctrl+C to stop)")
    p.add_argument("--state", type=Path, default=DEFAULT_STATE_PATH, help="alert-state file (default .state/alerts.json)")
    p.add_argument("--quiet", action="store_true", help="don't print the product table")
    p.add_argument("--test-alert", action="store_true", help="send one test message to Discord and exit")
    args = p.parse_args(argv)
    module, default_url, _, _ = SOURCES[args.source]
    args.url = args.url or default_url
    args.scrape = module.scrape
    return args


def run_once(args: argparse.Namespace, scrape=None, send=send_discord) -> int:
    """One check. Returns 0 ok, 1 fetch failed, 2 notify failed."""
    scrape = scrape or args.scrape
    try:
        products = scrape(args.url)
    except FetchError as exc:
        # Monitoring error, NOT a stock change: state is left untouched.
        log(f"ERROR: {exc} (availability unknown; state unchanged)", err=True)
        return 1
    total = len(products)
    if SOURCES[args.source][3] and not args.all:
        products = filter_products(products, load_terms(args.terms))
    if not args.quiet and products:
        print(format_table(products))
    log(f"Checked {args.url}: {total} items, {len(products)} match")
    if total == 0:
        log("No items found: the page layout may have changed.", err=True)
        return 0
    use_targets = args.max_price is None and SOURCES[args.source][3]
    if args.max_price is None and not use_targets:
        return 0  # nothing to alert on
    targets = load_targets(args.targets) if use_targets else {}

    state = AlertState(args.state)
    extra_fp: dict[int, str | None] = {}
    to_send: list[tuple[Product, str, Decimal, dict]] = []
    for p in products:
        extra: dict = {}
        threshold = args.max_price
        fp = None
        if SOURCES[args.source][3]:
            hw = detect(p.name)
            fp = fingerprint(hw.cpu, hw.gpu, p.price) if not hw.conflict else None
            extra = {"hardware": hw.label(), "confidence": confidence(p, hw)}
            if use_targets:
                threshold = target_for(hw, targets)
                if threshold is None:
                    if hw.cpu or hw.gpu or hw.conflict:  # looks like a PC: say why it was skipped
                        log(f"No target for {extra['hardware']}: {p.name[:70]}")
                    continue  # flagged, never guessed
        reason = decide_alert(p, state.get(p.url), threshold)
        dup = state.duplicate_of(fp, p) if reason else None
        if dup:
            # Same CPU/GPU/price already alerted from another link: remember it, stay quiet.
            log(f"Duplicate of {dup['source']} alert ({dup['url']}): {p.name[:60]}")
            reason = None
        if reason is None:
            state.record(p, threshold)
        elif len(to_send) < args.limit:
            if extra:
                extra["score"] = classify(p.price, threshold)
            to_send.append((p, reason, threshold, extra))
            extra_fp[id(p)] = fp
        # else: over the limit; leave state alone so it alerts next check

    log(f"{len(to_send)} new alert(s)" + (f" at or below {args.max_price}" if args.max_price else " (per-hardware targets)"))
    if args.dry_run:
        for p, reason, threshold, extra in to_send:
            print("\n--- dry run: would send ---\n" + format_alert(p, threshold, reason, **extra))
        return 0

    code = 0
    if to_send:
        load_env()
        try:
            url = get_webhook_url()
            for p, reason, threshold, extra in to_send:
                is_pounce = "score" in extra and extra["score"].label == "POUNCE"
                send(format_alert(p, threshold, reason, **extra), url, mention=pounce_mention() if is_pounce else "")
                state.record(p, threshold)  # only after a successful send
                state.mark_alerted(extra_fp.get(id(p)), p)
        except NotifyError as exc:
            log(f"ERROR: {exc} (unsent alerts will retry next check)", err=True)
            code = 2
    state.save()
    if to_send and code == 0:
        log(f"Sent {len(to_send)} Discord alert(s).")
    return code


def send_test_alert(send=send_discord) -> int:
    load_env()
    try:
        send(format_test_alert(), get_webhook_url())
    except NotifyError as exc:
        log(f"ERROR: {exc}", err=True)
        return 2
    log("Test alert sent to Discord.")
    return 0


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.test_alert:
        return send_test_alert()
    if args.every is None:
        return run_once(args)
    minutes = max(args.every, SOURCES[args.source][2])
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
