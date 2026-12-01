"""Remembers what we've already alerted on, so we don't spam duplicates.

Stored as a small JSON file keyed by product URL. Each record is the last
snapshot we *acted on*: price, availability, and whether it was under the
threshold. A record is written only after a successful check (and, for
alerts, a successful send), so a failed request never changes state.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

from pc_deal_hunter.models import Availability, Product

DEFAULT_STATE_PATH = Path(__file__).resolve().parent.parent / ".state" / "alerts.json"


@dataclass
class Seen:
    price: str | None  # stored as text to keep Decimal precision
    availability: str
    under_threshold: bool
    updated_at: str


def decide_alert(product: Product, prev: Seen | None, max_price: Decimal) -> str | None:
    """Return the reason to alert, or None. Assumes the request succeeded."""
    if product.price is None or product.price > max_price:
        return None
    if prev is None:
        return "New deal"
    if not prev.under_threshold:
        return "Dropped under your threshold"
    if prev.price is not None and product.price < Decimal(prev.price):
        return f"Price drop (was {Decimal(prev.price):.2f})"
    if product.availability is Availability.IN_STOCK and prev.availability != Availability.IN_STOCK.value:
        return "Back in stock"
    return None


class AlertState:
    def __init__(self, path: Path = DEFAULT_STATE_PATH):
        self.path = Path(path)
        self.records: dict[str, Seen] = {}
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self.records = {k: Seen(**v) for k, v in raw.items()}
            except (json.JSONDecodeError, TypeError) as exc:
                # Corrupt file: start fresh but say so (may cause one round of repeat alerts).
                print(f"WARNING: ignoring unreadable state file {self.path}: {exc}")

    def get(self, key: str) -> Seen | None:
        return self.records.get(key)

    def record(self, product: Product, max_price: Decimal) -> None:
        self.records[product.url] = Seen(
            price=None if product.price is None else str(product.price),
            availability=product.availability.value,
            under_threshold=product.price is not None and product.price <= max_price,
            updated_at=product.observed_at.isoformat(),
        )

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({k: asdict(v) for k, v in self.records.items()}, indent=2), encoding="utf-8")
        tmp.replace(self.path)  # atomic: never leaves a half-written file
