from decimal import Decimal
from pathlib import Path

import pytest
import requests

from pc_deal_hunter.__main__ import format_table
from pc_deal_hunter.http import FetchError, fetch_html
from pc_deal_hunter.models import Availability
from pc_deal_hunter.sources.books_toscrape import parse_availability, parse_listing, parse_price

FIXTURE = Path(__file__).parent / "fixtures" / "books_listing.html"


@pytest.fixture
def products():
    return parse_listing(FIXTURE.read_text(encoding="utf-8"), page_url="https://books.toscrape.com/")


def test_parses_every_valid_card_and_skips_broken_one(products):
    assert [p.name for p in products] == ["A Light in the Attic", "Sold Out Book", "Mystery Book", "Bare Book"]


def test_uses_full_title_not_truncated_text(products):
    assert products[0].name == "A Light in the Attic"


def test_price_and_currency(products):
    assert products[0].price == Decimal("51.77")
    assert products[0].currency == "GBP"
    assert products[1].price == Decimal("1234.50")


def test_missing_or_malformed_price_is_none_not_zero(products):
    assert products[2].price is None
    assert products[3].price is None


def test_availability_states(products):
    assert products[0].availability is Availability.IN_STOCK
    assert products[1].availability is Availability.OUT_OF_STOCK
    # Unrecognised or missing text must be UNKNOWN, never out of stock.
    assert products[2].availability is Availability.UNKNOWN
    assert products[3].availability is Availability.UNKNOWN


def test_urls_are_absolute(products):
    assert products[0].url == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"


def test_observation_timestamp_is_utc(products):
    assert products[0].observed_at.tzinfo is not None


@pytest.mark.parametrize("text,expected", [("£0.99", Decimal("0.99")), ("$2,099", Decimal("2099")), ("", None), (None, None)])
def test_parse_price(text, expected):
    assert parse_price(text)[0] == expected


def test_parse_availability_handles_whitespace():
    assert parse_availability("\n   In   stock (22 available)\n") is Availability.IN_STOCK


def test_format_table_shows_na_for_missing_price(products):
    out = format_table(products)
    assert "£51.77" in out and "N/A" in out and "out_of_stock" in out


def test_failed_request_raises_fetch_error_not_empty_result(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("network down")

    session = requests.Session()
    monkeypatch.setattr(session, "get", boom)
    with pytest.raises(FetchError):
        fetch_html("https://example.invalid/", session=session)
