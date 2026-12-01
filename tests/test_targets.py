from decimal import Decimal
from pathlib import Path

import pytest

from pc_deal_hunter.__main__ import parse_args, run_once
from pc_deal_hunter.hardware import DEFAULT_TARGETS_PATH, Hardware, detect, load_targets, target_for
from pc_deal_hunter.sources.slickdeals import parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "slickdeals_frontpage.xml"
TARGETS = load_targets(DEFAULT_TARGETS_PATH)


def test_default_table_loads_all_seven_rows():
    assert len(TARGETS) == 7
    assert TARGETS[("9800x3d", "9070xt")] == Decimal("2099")


@pytest.mark.parametrize("title,cpu,gpu", [
    ("Ryzen 7 9800X3D, Radeon RX 9070XT 16GB", "9800x3d", "9070xt"),
    ("9800X3D / RX 9070 GRE 12GB", "9800x3d", "9070gre"),
    ("9800X3D RTX 5070 Ti", "9800x3d", "5070ti"),
    ("Gaming PC 32GB DDR5", None, None),
])
def test_detect(title, cpu, gpu):
    hw = detect(title)
    assert (hw.cpu, hw.gpu) == (cpu, gpu)


def test_several_options_in_title_is_a_conflict_not_a_guess():
    hw = detect("Choose 9800X3D with RX 9070 XT or RTX 5080")
    assert hw.gpu is None and hw.conflict


def test_gre_pc_uses_gre_target_not_xt_target():
    assert target_for(detect("9800X3D RX 9070 GRE"), TARGETS) == Decimal("1600")


def test_unknown_combo_has_no_target():
    assert target_for(Hardware("9850x3d", "9070xt"), TARGETS) is None
    assert target_for(Hardware(None, "9070xt"), TARGETS) is None


def test_bad_targets_file_fails_loudly(tmp_path):
    f = tmp_path / "t.toml"
    f.write_text('[[target]]\ncpu = "Pentium"\ngpu = "RX 9070 XT"\nmax_price = 1\n')
    with pytest.raises(ValueError):
        load_targets(f)


def test_feed_check_alerts_only_deals_under_their_own_target(monkeypatch, tmp_path):
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1/fake")
    monkeypatch.setattr("pc_deal_hunter.__main__.load_env", lambda: None)
    sent = []
    args = parse_args(["--source", "slickdeals", "--state", str(tmp_path / "s.json"), "--quiet"])
    items = parse_feed(FIXTURE.read_text(encoding="utf-8"))
    assert run_once(args, scrape=lambda u: items, send=lambda c, u, mention="": sent.append((mention, c))) == 0
    # Fixture: 9800X3D/9070XT at $1,799.99 (target 2099) -> alert;
    # 7800X3D/9070XT at $1,849 (target 1800) -> no alert; 9800X3D/5070Ti with no price -> no alert.
    assert len(sent) == 1
    mention, msg = sent[0]
    assert "iBUYPOWER" in msg and "Ryzen 7 9800X3D + RX 9070 XT" in msg
    assert "$299.01 under" in msg and "unverified" in msg
    # $1,799.99 is just over the $1,799 "Phenomenal" cutoff -> Excellent, still POUNCE with a ping.
    assert "PC DEAL ALERT — POUNCE** (Excellent)" in msg
    assert "Data confidence: Medium (price from a deal post, stock unknown)" in msg
    assert mention == "@here"
