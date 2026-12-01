from datetime import datetime, timezone
from decimal import Decimal

import pytest

from pc_deal_hunter.hardware import Hardware
from pc_deal_hunter.models import Availability, Product
from pc_deal_hunter.scoring import classify, confidence

T = Decimal("2099")


@pytest.mark.parametrize("price,label,band", [
    ("1799", "POUNCE", "Phenomenal"),
    ("1800", "POUNCE", "Excellent"),
    ("1999", "POUNCE", "Excellent"),
    ("2000", "WATCH", "Meets target"),
    ("2099", "WATCH", "Meets target"),
    ("2199", "WATCH", "Consider if parts are better"),
    ("2300", "PASS", "Generally wait"),
    ("2400", "PASS", "Poor value"),
])
def test_bands_match_project_context_for_9070xt(price, label, band):
    s = classify(Decimal(price), T)
    assert (s.label, s.band) == (label, band)


def test_bands_scale_to_other_targets():
    # 9070 GRE target $1,600: phenomenal cutoff ~ 1600 * 1799/2099 = $1,371
    assert classify(Decimal("1370"), Decimal("1600")).band == "Phenomenal"
    assert classify(Decimal("1600"), Decimal("1600")).label == "WATCH"


def test_percent_vs_target():
    assert classify(Decimal("1799.99"), T).pct_vs_target == Decimal("-14.2")


def make(verified=True, availability=Availability.IN_STOCK):
    return Product("PC", Decimal("1"), "USD", availability, "u", "t", datetime.now(timezone.utc), verified)


GOOD_HW = Hardware("9800x3d", "9070xt")


def test_confidence_levels():
    assert confidence(make(), GOOD_HW) == ("High", [])
    assert confidence(make(False, Availability.UNKNOWN), GOOD_HW)[0] == "Medium"
    assert confidence(make(), Hardware(None, "9070xt"))[0] == "Low"
    assert confidence(make(True, Availability.OUT_OF_STOCK), GOOD_HW)[0] == "Low"
