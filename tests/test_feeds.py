"""DealNews + TechBargains parsers and cross-source dedupe."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from pc_deal_hunter.__main__ import parse_args, run_once
from pc_deal_hunter.models import Availability, Product
from pc_deal_hunter.search_terms import DEFAULT_TERMS_PATH, filter_products, load_terms
from pc_deal_hunter.sources import dealnews, techbargains
from pc_deal_hunter.sources.feedutil import clean_url
from pc_deal_hunter.state import fingerprint

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def dn():
    return dealnews.parse_feed((FIX / "dealnews_computers.xml").read_text(encoding="utf-8"))


@pytest.fixture
def tb():
    return techbargains.parse_feed((FIX / "techbargains.xml").read_text(encoding="utf-8"))


def test_dealnews_uses_structured_price_and_retailer(dn):
    assert len(dn) == 4  # empty title skipped
    assert dn[0].price == Decimal("1749.00") and dn[0].retailer == "Newegg"
    assert dn[0].url == "https://www.dealnews.com/products/iBUYPOWER/Slate-Gaming-PC/900001.html"


def test_dealnews_falls_back_to_title_price(dn):
    assert dn[1].price == Decimal("1799.99") and dn[1].retailer == "Micro Center"
    assert dn[3].price is None  # "Up to 58% off" has no price; never 0


def test_techbargains_parses_vendor_and_keeps_real_query_params(tb):
    assert len(tb) == 3
    assert tb[0].price == Decimal("1749.99") and tb[0].retailer == "Newegg"
    assert tb[0].url == "https://www.newegg.com/p/N82E16883230999?Item=N82E16883230999"
    assert tb[1].url == "https://www.amazon.com/gp/product/B0DKFMSMYK/ref=ox_sc_act_title_1"


def test_techbargains_unescapes_titles(tb):
    assert tb[2].name == "Fender Telecaster Bamboo Cutting Board & Stand $24.11"


def test_feed_items_are_unverified_and_stock_unknown(dn, tb):
    for p in dn + tb:
        assert not p.price_verified and p.availability is Availability.UNKNOWN


def test_default_terms_keep_only_target_pcs(dn, tb):
    terms = load_terms(DEFAULT_TERMS_PATH)
    assert [p.retailer for p in filter_products(dn, terms)] == ["Newegg", "Micro Center"]
    assert [p.retailer for p in filter_products(tb, terms)] == ["Newegg"]  # bare CPU deal is not a PC


def test_clean_url_strips_only_tracking():
    assert clean_url("https://x.com/a?utm_source=rss&id=5&iref=rss") == "https://x.com/a?id=5"


def test_fingerprint_needs_cpu_gpu_and_price():
    assert fingerprint("9800x3d", "9070xt", Decimal("1749.99")) == "9800x3d|9070xt|1749"
    assert fingerprint("9800x3d", None, Decimal("1749")) is None
    assert fingerprint("9800x3d", "9070xt", None) is None


# --- cross-source dedupe through a full check ---

NOW = datetime(2026, 12, 3, 17, 0, tzinfo=timezone.utc)


def pc(source, url, price="1749", at=NOW):
    return Product("Gaming PC Ryzen 7 9800X3D RX 9070 XT 32GB 2TB", Decimal(price), "USD",
                   Availability.UNKNOWN, url, source, at, price_verified=False)


class Sender:
    def __init__(self):
        self.sent = []

    def __call__(self, content, url, mention=""):
        self.sent.append(content)


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/fake")
    monkeypatch.setattr("pc_deal_hunter.__main__.load_env", lambda: None)
    return tmp_path


def check(tmp_path, source, products, sender):
    a = parse_args(["--source", source, "--state", str(tmp_path / "s.json"), "--quiet"])
    return run_once(a, scrape=lambda u: products, send=sender)


def test_same_deal_from_second_source_is_not_alerted_twice(env):
    s = Sender()
    check(env, "slickdeals", [pc("slickdeals", "https://slickdeals.net/f/1")], s)
    check(env, "dealnews", [pc("dealnews", "https://www.dealnews.com/1.html")], s)
    check(env, "techbargains", [pc("techbargains", "https://www.newegg.com/p/1", price="1749.99")], s)
    assert len(s.sent) == 1


def test_different_price_from_second_source_still_alerts(env):
    s = Sender()
    check(env, "slickdeals", [pc("slickdeals", "https://slickdeals.net/f/1")], s)
    check(env, "dealnews", [pc("dealnews", "https://www.dealnews.com/2.html", price="1699")], s)
    assert len(s.sent) == 2


def test_duplicate_window_expires(env):
    s = Sender()
    check(env, "slickdeals", [pc("slickdeals", "https://slickdeals.net/f/1")], s)
    later = NOW + timedelta(days=4)
    check(env, "dealnews", [pc("dealnews", "https://www.dealnews.com/1.html", at=later)], s)
    assert len(s.sent) == 2


def test_alert_shows_store(env):
    s = Sender()
    p = Product("PC 9800X3D RX 9070 XT", Decimal("1749"), "USD", Availability.UNKNOWN,
                "https://www.dealnews.com/1.html", "dealnews", NOW, price_verified=False, retailer="Micro Center")
    check(env, "dealnews", [p], s)
    assert "Store: Micro Center" in s.sent[0]
