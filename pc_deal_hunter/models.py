"""Source-independent data shapes shared by every adapter."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum


class Availability(str, Enum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    # Text we could not classify. Never treat this as out of stock.
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Product:
    name: str
    price: Decimal | None  # None when the listed price is missing or malformed
    currency: str | None
    availability: Availability
    url: str
    source: str
    observed_at: datetime  # UTC time the page was parsed
    # False when the price comes from a deal post/feed rather than the retailer's own page.
    price_verified: bool = True
    # Store selling the item when the source says so (e.g. "Newegg"); None if unknown.
    retailer: str | None = None
