"""Deal quality (POUNCE / WATCH / PASS) and data confidence, kept separate.

Price bands come from PROJECT_CONTEXT.md for 9800X3D + RX 9070 XT (target $2,099):
  <= $1,799 phenomenal, <= $1,999 excellent, <= $2,099 meets target,
  <= $2,199 consider, <= $2,399 wait, above that poor.
Each band is stored as a ratio of the target so it scales to every combo in targets.toml.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from pc_deal_hunter.hardware import Hardware
from pc_deal_hunter.models import Availability, Product

_T = Decimal("2099")
# (upper bound as a fraction of target, label, band description)
BANDS = [
    (Decimal("1799") / _T, "POUNCE", "Phenomenal"),
    (Decimal("1999") / _T, "POUNCE", "Excellent"),
    (Decimal("1"), "WATCH", "Meets target"),
    (Decimal("2199") / _T, "WATCH", "Consider if parts are better"),
    (Decimal("2399") / _T, "PASS", "Generally wait"),
]


@dataclass(frozen=True)
class Score:
    label: str  # POUNCE / WATCH / PASS
    band: str
    pct_vs_target: Decimal  # negative = under target, e.g. -14.3


def classify(price: Decimal, target: Decimal) -> Score:
    ratio = price / target
    pct = ((ratio - 1) * 100).quantize(Decimal("0.1"))
    for limit, label, band in BANDS:
        if ratio <= limit:
            return Score(label, band, pct)
    return Score("PASS", "Poor value", pct)


def confidence(product: Product, hw: Hardware) -> tuple[str, list[str]]:
    """How much to trust the data (not how good the deal is)."""
    reasons = []
    if hw.cpu is None or hw.gpu is None or hw.conflict:
        reasons.append("hardware not clearly identified")
    if not product.price_verified:
        reasons.append("price from a deal post")
    if product.availability is not Availability.IN_STOCK:
        reasons.append("stock unknown" if product.availability is Availability.UNKNOWN else "listed out of stock")
    if any(r.startswith("hardware") or r == "listed out of stock" for r in reasons):
        level = "Low"
    elif reasons:
        level = "Medium"
    else:
        level = "High"
    return level, reasons
