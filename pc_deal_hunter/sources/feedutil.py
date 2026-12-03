"""Small helpers shared by the RSS feed adapters."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_DOLLARS = re.compile(r"\$\s?(\d[\d,]*(?:\.\d{1,2})?)")
_TRACKING = re.compile(r"^(utm_.*|iref|ref|ref_|smid|th|psc|tag)$", re.I)


def to_decimal(text: str | None) -> Decimal | None:
    if not text:
        return None
    try:
        return Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        return None


def title_price(title: str) -> Decimal | None:
    """First $ amount in a deal title (e.g. "... $1,799.99 + free shipping")."""
    m = _DOLLARS.search(title)
    return to_decimal(m.group(1)) if m else None


def clean_url(url: str) -> str:
    """Drop tracking params so the same deal always has the same key; keep real ones (e.g. Item=)."""
    parts = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not _TRACKING.match(k)])
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))
