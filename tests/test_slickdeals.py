from decimal import Decimal
from pathlib import Path

import pytest

from pc_deal_hunter.models import Availability
from pc_deal_hunter.search_terms import DEFAULT_TERMS_PATH, filter_products, load_terms, matches, normalize
from pc_deal_hunter.sources.slickdeals import parse_feed, parse_title_price

FIXTURE = Path(__file__).parent / "fixtures" / "slickdeals_frontpage.xml"


@pytest.fixture
def items():
    return parse_feed(FIXTURE.read_text(encoding="utf-8"))


def test_parses_items_and_skips_empty_title(items):
    assert len(items) == 5


def test_price_from_title_uses_dollar_amount_not_first_number(items):
    assert items[0].price == Decimal("1799.99")
    assert items[4].price == Decimal("210.80")  # not the "40" in "40-Oz"
    assert items[3].price is None


def test_feed_prices_are_unverified_and_availability_unknown(items):
    assert all(not p.price_verified for p in items)
    assert all(p.availability is Availability.UNKNOWN for p in items)


def test_tracking_params_removed_from_url(items):
    assert items[0].url == "https://slickdeals.net/f/1000001-ibuypower-y40-gaming-desktop"


def test_default_terms_pick_only_target_pcs(items):
    names = [p.name for p in filter_products(items, load_terms(DEFAULT_TERMS_PATH))]
    assert len(names) == 3
    assert names[0].startswith("iBUYPOWER") and names[1].startswith("CyberPowerPC") and names[2].startswith("Skytech")


def test_gpu_suffix_spacing_is_normalized():
    assert normalize("RX 9070 XT") == normalize("RX 9070XT") == normalize("rx-9070-xt")


@pytest.mark.parametrize("title,expected", [
    ("Ryzen 7 9800X3D / RX 9070 XT desktop", True),
    ("9800X3D with RX 9070 GRE", False),  # GRE is a different card than XT
    ("Ryzen 9 9850X3D gaming PC", False),  # not in this small test term list
    ("9070 XT graphics card only", False),  # needs the CPU too
])
def test_matches(title, expected):
    assert matches(title, [normalize("9800X3D 9070 XT")]) is expected


@pytest.mark.parametrize("title,price", [("Deal $1,799.99 after rebate", Decimal("1799.99")), ("from $9", Decimal("9")), ("No price", None)])
def test_parse_title_price(title, price):
    assert parse_title_price(title) == price
