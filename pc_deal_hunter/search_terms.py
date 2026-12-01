"""Configurable keyword matching for deal titles (see search_terms.txt)."""
from __future__ import annotations

import re
from pathlib import Path

from pc_deal_hunter.models import Product

DEFAULT_TERMS_PATH = Path(__file__).resolve().parent.parent / "search_terms.txt"

# Join GPU suffixes to their model number so "9070 XT", "9070-XT" and "9070XT" all become "9070xt".
_SUFFIX = re.compile(r"\b(\d{4}) (xt|xtx|gre|ti|super)\b")


def normalize(text: str) -> set[str]:
    t = re.sub(r"[^a-z0-9]+", " ", text.lower())
    t = _SUFFIX.sub(r"\1\2", t)
    return set(t.split())


def load_terms(path: Path = DEFAULT_TERMS_PATH) -> list[set[str]]:
    terms = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(normalize(line))
    return terms


def matches(title: str, terms: list[set[str]]) -> bool:
    words = normalize(title)
    return any(term <= words for term in terms)


def filter_products(products: list[Product], terms: list[set[str]]) -> list[Product]:
    return [p for p in products if matches(p.name, terms)]
