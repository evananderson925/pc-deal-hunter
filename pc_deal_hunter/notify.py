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


def format_alert(product: Product, max_price: Decimal, reason: str | None = None, hardware: str | None = None) -> str:
    sym = _SYMBOLS.get(product.currency or "", "")
    savings = max_price - product.price
    return "\n".join([
        "**PRICE ALERT**" + (f" — {reason}" if reason else ""),
        f"**{product.name}**",
        *([f"Hardware (from title): {hardware}"] if hardware else []),
        f"Price: {sym}{product.price:.2f} (threshold {sym}{max_price:.2f}, {sym}{savings:.2f} under)"
        + ("" if product.price_verified else " — unverified, from a deal post; check the retailer"),
        f"Availability: {_AVAILABILITY_TEXT[product.availability.value]}",
        f"Source: {product.source}",
        f"Link: {product.url}",
        f"Last checked: {product.observed_at:%Y-%m-%d %H:%M} UTC",
    ])


def get_webhook_url() -> str:
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not url:
        raise NotifyError("DISCORD_WEBHOOK_URL is not set (add it to .env).")
    return url


def send_discord(content: str, webhook_url: str, session: requests.Session | None = None) -> None:
    s = session or requests.Session()
    try:
        resp = s.post(webhook_url, json={"content": content[:2000]}, timeout=DEFAULT_TIMEOUT)
    except requests.RequestException as exc:
        raise NotifyError(f"Discord request failed ({type(exc).__name__}).") from None
    if resp.status_code >= 400:
        raise NotifyError(f"Discord rejected the message (HTTP {resp.status_code}).")
