from datetime import datetime, timezone
from decimal import Decimal

import pytest

from pc_deal_hunter.__main__ import parse_args, run_once
from pc_deal_hunter.http import FetchError
from pc_deal_hunter.models import Availability, Product
from pc_deal_hunter.state import AlertState, Seen, decide_alert

IN, OUT, UNK = Availability.IN_STOCK, Availability.OUT_OF_STOCK, Availability.UNKNOWN
T = Decimal("2099")


def make(price, availability=IN, url="https://example.com/pc"):
    return Product("Test PC", None if price is None else Decimal(price), "USD", availability,
                   url, "test", datetime(2026, 12, 1, tzinfo=timezone.utc))


def seen(price, availability=IN, under=True):
    return Seen(price=price, availability=availability.value, under_threshold=under, updated_at="x")


# --- decision rules ---

def test_first_time_under_threshold_alerts():
    assert decide_alert(make("1999"), None, T) == "New deal"


def test_same_deal_again_is_silent():
    assert decide_alert(make("1999"), seen("1999"), T) is None


def test_price_rise_while_still_under_is_silent():
    assert decide_alert(make("2050"), seen("1999"), T) is None


def test_price_drop_alerts():
    assert decide_alert(make("1899"), seen("1999"), T).startswith("Price drop")


def test_back_in_stock_alerts():
    assert decide_alert(make("1999", IN), seen("1999", OUT), T) == "Back in stock"
    assert decide_alert(make("1999", IN), seen("1999", UNK), T) == "Back in stock"


def test_recrossing_threshold_alerts():
    assert decide_alert(make("2000"), seen("2200", under=False), T) == "Dropped under your threshold"


def test_over_threshold_or_missing_price_never_alerts():
    assert decide_alert(make("2200"), None, T) is None
    assert decide_alert(make(None), None, T) is None


# --- full check with fake scraper / sender ---

class Sender:
    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def __call__(self, content, url, mention=""):
        from pc_deal_hunter.notify import NotifyError
        if self.fail:
            raise NotifyError("boom")
        self.sent.append(content)


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/fake")
    monkeypatch.setattr("pc_deal_hunter.__main__.load_env", lambda: None)
    return tmp_path


def args_for(tmp_path, *extra):
    return parse_args(["--max-price", "2099", "--state", str(tmp_path / "s.json"), "--quiet", *extra])


def test_second_identical_check_sends_nothing(env):
    sender, products = Sender(), [make("1999")]
    a = args_for(env)
    assert run_once(a, scrape=lambda u: products, send=sender) == 0
    assert run_once(a, scrape=lambda u: products, send=sender) == 0
    assert len(sender.sent) == 1


def test_failed_request_leaves_state_untouched(env):
    sender = Sender()
    a = args_for(env)
    run_once(a, scrape=lambda u: [make("1999")], send=sender)
    before = (env / "s.json").read_text()

    def fail(u):
        raise FetchError("down")

    assert run_once(a, scrape=fail, send=sender) == 1
    assert (env / "s.json").read_text() == before
    # Recovery with the same data must not re-alert.
    run_once(a, scrape=lambda u: [make("1999")], send=sender)
    assert len(sender.sent) == 1


def test_failed_send_retries_next_check(env):
    a = args_for(env)
    assert run_once(a, scrape=lambda u: [make("1999")], send=Sender(fail=True)) == 2
    ok = Sender()
    run_once(a, scrape=lambda u: [make("1999")], send=ok)
    assert len(ok.sent) == 1


def test_limit_defers_extra_alerts_to_next_check(env):
    products = [make("1999", url=f"https://example.com/{i}") for i in range(3)]
    a = args_for(env, "--limit", "2")
    s = Sender()
    run_once(a, scrape=lambda u: products, send=s)
    assert len(s.sent) == 2
    run_once(a, scrape=lambda u: products, send=s)
    assert len(s.sent) == 3


def test_dry_run_does_not_save_state(env):
    run_once(args_for(env, "--dry-run"), scrape=lambda u: [make("1999")], send=Sender())
    assert not (env / "s.json").exists()


def test_corrupt_state_file_is_ignored(tmp_path):
    f = tmp_path / "s.json"
    f.write_text("{not json")
    assert AlertState(f).records == {}
