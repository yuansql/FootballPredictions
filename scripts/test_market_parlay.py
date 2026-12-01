#!/usr/bin/env python3
"""market_parlay 离线自检：不联网，用假赔率验证双选回本门槛与奖金口径。"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from market_parlay import best_parlays, build_candidates  # noqa: E402

TTG = {0: 9.0, 1: 4.5, 2: 3.2, 3: 3.4, 4: 5.5, 5: 10.0, 6: 20.0, 7: 30.0}
MATCHES = {
    i: {"id": i, "num": f"周二00{i}", "league": "测", "home": f"H{i}", "away": f"A{i}",
        "spf_sp": {"主": 1.50, "平": 3.90, "客": 5.50}, "ttg_sp": dict(TTG)}
    for i in (1, 2)
}


def run(form):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        best_parlays(build_candidates(MATCHES), form, 2.0, 3)
    return out.getvalue()


def test_fav_ttg_breaks_even_on_worst_hit():
    text = run("fav-ttg")
    assert "4注" in text and "主+平" in text, text
    # 最差中法：主胜1.50 × 2球3.20 = 4.80 → 返还 9.60 ≥ 本金 8
    assert "命中返还=9.60" in text and "净=+1.60" in text, text


def test_fav_double_never_pairs_with_fav_double():
    cands = build_candidates(MATCHES)
    favs = [c for c in cands if c["play"] == "不败"]
    assert len(favs) == 2
    worst = min(favs[0]["sps"]) * min(favs[1]["sps"])
    assert worst < 4, "不败×不败最差中法 1.5×1.5=2.25 < 4 注，中了也亏"


def test_payout_has_no_extra_haircut():
    text = run("spf-spf")
    # 主胜1.50×主胜1.50=2.25 → 返还 4.50（不再乘 0.65）
    assert "命中返还=4.50～4.50" in text, text


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("OK")
