"""Discord webhook notifications.

The webhook URL is a secret: it is read from the environment and never
printed. Error messages below deliberately leave the URL out.
"""
from __future__ import annotations

import os
from decimal import Decimal

import requests

from pc_deal_hunter.http import DEFAULT_TIMEOUT
from pc_deal_hunter.models import Product
from pc_deal_hunter.scoring import Score

_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€"}
_AVAILABILITY_TEXT = {
    "in_stock": "Listed as in stock",
    "out_of_stock": "Listed as out of stock",
    "unknown": "Unknown",
}


class NotifyError(Exception):
    pass


def meets_threshold(product: Product, max_price: Decimal) -> bool:
    # A missing price never counts as a deal.
    return product.price is not None and product.price <= max_price


def format_alert(
    product: Product,
    max_price: Decimal,
    reason: str | None = None,
    hardware: str | None = None,
    score: Score | None = None,
    confidence: tuple[str, list[str]] | None = None,
) -> str:
    sym = _SYMBOLS.get(product.currency or "", "")
    savings = max_price - product.price
    if score:
        header = f"**PC DEAL ALERT — {score.label}** ({score.band})"
    else:
        header = "**PRICE ALERT**"
    lines = [
        header + (f" — {reason}" if reason else ""),
        f"**{product.name}**",
        *([f"Hardware (from title): {hardware}"] if hardware else []),
        f"Price: {sym}{product.price:,.2f} (target {sym}{max_price:,.2f}, {sym}{savings:,.2f} under"
        + (f", {abs(score.pct_vs_target)}%" if score else "") + ")"
        + ("" if product.price_verified else " — unverified, check the retailer"),
    ]
    if confidence:
        level, why = confidence
        lines.append(f"Data confidence: {level}" + (f" ({', '.join(why)})" if why else ""))
    lines += [
        f"Availability: {_AVAILABILITY_TEXT[product.availability.value]}",
        *([f"Store: {product.retailer}"] if product.retailer else []),
        f"Source: {product.source}",
        f"Link: {product.url}",
        f"Last checked: {product.observed_at:%Y-%m-%d %H:%M} UTC",
    ]
    return "\n".join(lines)


def pounce_mention() -> str:
    """Text prepended to POUNCE alerts. Set POUNCE_MENTION to empty or "none" to turn off."""
    value = os.environ.get("POUNCE_MENTION", "@here").strip()
    return "" if value.lower() == "none" else value


def format_test_alert() -> str:
    from datetime import datetime, timezone
    return (
        "**TEST ALERT** from PC Deal Hunter\n"
        "If you can read this, Discord alerts are working. This is not a deal.\n"
        f"Sent: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC"
    )


def get_webhook_url() -> str:
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not url:
        raise NotifyError("DISCORD_WEBHOOK_URL is not set (add it to .env).")
    return url


def send_discord(content: str, webhook_url: str, session: requests.Session | None = None, mention: str = "") -> None:
    s = session or requests.Session()
    if mention:
        content = f"{mention} {content}"
    # Only allow @here/@everyone pings when we add the mention ourselves; a deal title
    # containing "@everyone" can never ping anyone.
    body = {"content": content[:2000], "allowed_mentions": {"parse": ["everyone"] if mention else []}}
    try:
        resp = s.post(webhook_url, json=body, timeout=DEFAULT_TIMEOUT)
    except requests.RequestException as exc:
        raise NotifyError(f"Discord request failed ({type(exc).__name__}).") from None
    if resp.status_code >= 400:
        raise NotifyError(f"Discord rejected the message (HTTP {resp.status_code}).")
