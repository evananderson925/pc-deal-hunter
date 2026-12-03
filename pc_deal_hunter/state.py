"""Remembers what we've already alerted on, so we don't spam duplicates.

Stored as a small JSON file keyed by product URL. Each record is the last
snapshot we *acted on*: price, availability, and whether it was under the
threshold. A record is written only after a successful check (and, for
alerts, a successful send), so a failed request never changes state.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from pc_deal_hunter.models import Availability, Product

DEFAULT_STATE_PATH = Path(__file__).resolve().parent.parent / ".state" / "alerts.json"
# How long an alerted deal blocks the same deal from other sources.
DUPLICATE_WINDOW = timedelta(days=3)


def fingerprint(cpu: str | None, gpu: str | None, price: Decimal | None) -> str | None:
    """Source-independent identity of a PC deal: same CPU, GPU and whole-dollar price.

    Different sites link the same deal with different URLs, so URLs can't dedupe
    across sources. None when we can't tell (no hardware or price): never deduped.
    """
    if cpu is None or gpu is None or price is None:
        return None
    return f"{cpu}|{gpu}|{int(price)}"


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
        # fingerprint -> {"url": ..., "source": ..., "at": iso time} of deals already alerted.
        self.fp_path = self.path.with_name(self.path.stem + "-fingerprints.json")
        self.fingerprints: dict[str, dict] = {}
        if self.fp_path.exists():
            try:
                self.fingerprints = json.loads(self.fp_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                print(f"WARNING: ignoring unreadable state file {self.fp_path}: {exc}")
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self.records = {k: Seen(**v) for k, v in raw.items()}
            except (json.JSONDecodeError, TypeError) as exc:
                # Corrupt file: start fresh but say so (may cause one round of repeat alerts).
                print(f"WARNING: ignoring unreadable state file {self.path}: {exc}")

    def get(self, key: str) -> Seen | None:
        return self.records.get(key)

    def duplicate_of(self, fp: str | None, product: Product) -> dict | None:
        """The earlier alert this deal duplicates (same fingerprint, other URL, recent), else None."""
        prev = self.fingerprints.get(fp) if fp else None
        if not prev or prev["url"] == product.url:
            return None
        if product.observed_at - datetime.fromisoformat(prev["at"]) > DUPLICATE_WINDOW:
            return None
        return prev

    def mark_alerted(self, fp: str | None, product: Product) -> None:
        if fp:
            self.fingerprints[fp] = {"url": product.url, "source": product.source, "at": product.observed_at.isoformat()}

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
        cutoff = max((datetime.fromisoformat(v["at"]) for v in self.fingerprints.values()), default=None)
        if cutoff is not None:  # forget fingerprints older than the window
            self.fingerprints = {k: v for k, v in self.fingerprints.items()
                                 if cutoff - datetime.fromisoformat(v["at"]) <= DUPLICATE_WINDOW}
        tmp = self.fp_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.fingerprints, indent=2), encoding="utf-8")
        tmp.replace(self.fp_path)
