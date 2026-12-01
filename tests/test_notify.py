import os
from datetime import datetime, timezone
from decimal import Decimal

import pytest
import requests

from pc_deal_hunter import notify
from pc_deal_hunter.config import load_env
from pc_deal_hunter.models import Availability, Product

FAKE_URL = "https://discord.com/api/webhooks/123/SECRET-TOKEN"


def make(price, availability=Availability.IN_STOCK):
    return Product("Test PC", None if price is None else Decimal(price), "USD", availability,
                   "https://example.com/p", "test", datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc))


class FakeResp:
    def __init__(self, status):
        self.status_code = status


class FakeSession:
    def __init__(self, status=204, exc=None):
        self.status, self.exc, self.calls = status, exc, []

    def post(self, url, json, timeout):
        self.calls.append((url, json, timeout))
        if self.exc:
            raise self.exc
        return FakeResp(self.status)


def test_threshold_inclusive_and_ignores_missing_price():
    assert notify.meets_threshold(make("1799.99"), Decimal("1800"))
    assert notify.meets_threshold(make("1800"), Decimal("1800"))
    assert not notify.meets_threshold(make("1800.01"), Decimal("1800"))
    assert not notify.meets_threshold(make(None), Decimal("1800"))


def test_format_alert_contents():
    msg = notify.format_alert(make("1799.99"), Decimal("2099"))
    assert "$1,799.99" in msg and "$299.01 under" in msg
    assert "Listed as in stock" in msg and "https://example.com/p" in msg


def test_send_posts_json_with_timeout():
    s = FakeSession()
    notify.send_discord("hello", FAKE_URL, session=s)
    url, body, timeout = s.calls[0]
    assert body["content"] == "hello" and timeout > 0
    assert body["allowed_mentions"] == {"parse": []}  # titles can't ping anyone


def test_mention_is_prefixed_and_allowed():
    s = FakeSession()
    notify.send_discord("deal", FAKE_URL, session=s, mention="@here")
    body = s.calls[0][1]
    assert body["content"] == "@here deal" and body["allowed_mentions"] == {"parse": ["everyone"]}


def test_test_alert_says_it_is_not_a_deal():
    assert "not a deal" in notify.format_test_alert()


def test_http_error_message_hides_webhook_url():
    with pytest.raises(notify.NotifyError) as e:
        notify.send_discord("x", FAKE_URL, session=FakeSession(status=401))
    assert "SECRET-TOKEN" not in str(e.value) and "401" in str(e.value)


def test_network_error_message_hides_webhook_url():
    s = FakeSession(exc=requests.ConnectionError(f"failed to reach {FAKE_URL}"))
    with pytest.raises(notify.NotifyError) as e:
        notify.send_discord("x", FAKE_URL, session=s)
    assert "SECRET-TOKEN" not in str(e.value)
    assert e.value.__cause__ is None  # original exception (which contains the URL) is not chained


def test_missing_webhook_url(monkeypatch):
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)
    with pytest.raises(notify.NotifyError):
        notify.get_webhook_url()


def test_load_env_reads_file_but_real_env_wins(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("# comment\nFOO_TEST=from_file\nBAR_TEST='quoted'\n")
    monkeypatch.setenv("FOO_TEST", "from_env")
    monkeypatch.delenv("BAR_TEST", raising=False)
    load_env(f)
    assert os.environ["FOO_TEST"] == "from_env"
    assert os.environ["BAR_TEST"] == "quoted"
