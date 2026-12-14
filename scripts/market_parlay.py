#!/usr/bin/env python3
"""求中奖二串一组票器（V17.4.127 起废止 · 仅留档）。

亲爱的点名：日常只出研究票，不再调用本脚本、不交市场对照。
若仍手动运行：自动抓竞彩实际 SP（胜平负 + 进球数），按市场隐含概率组票。

原定位：面向「只想中奖、不追 EV」的求中奖玩法。概率来自 devig(市场隐含)，是公共信息共识，
不构成正期望承诺；返奖率按当天 SP 现算（1/Σ(1/SP)，二串一=两腿相乘），长期结构上为负。

联网抓取（竞彩官网 webapi）：
  1. 赛程+胜平负/让球 SP：getMatchListV1.qry
  2. 每场进球数 8 档 SP：getFixedBonusV1.qry?matchId=<id>

形态：
  --form spf-spf    胜平负 × 胜平负（跨场）← 默认；求中奖优先（通常更好中、本金更低）
  --form spf-ttg    胜平负 × 进球数双选（次选；复式 2 注，通常更难中）
  --form fav-ttg    热门不败双选 × 进球数双选（4 注 8 元；不败双选只许配进球数双选）
  --form both       三种形态都出（仅用户要对比时）

过滤：
  --min-sp   单式最低合计 SP（默认 2.00）；双选形态改用「最差命中也回本」：SP连乘≥注数
  --top      每种形态展示前 N 组（默认 5）

用法：
  python3 scripts/market_parlay.py                    # 默认胜平负×胜平负，SP>=2.00
  python3 scripts/market_parlay.py --form spf-ttg     # 点名胜平负+进球数双选
  python3 scripts/market_parlay.py --form both        # 两种都出做对比
  python3 scripts/market_parlay.py --min-sp 1.5 --top 8
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from itertools import combinations

API = "https://webapi.sporttery.cn/gateway/uniform/football"
HEADERS = {
    "Referer": "https://www.sporttery.cn/",
    "User-Agent": "Mozilla/5.0 (compatible; sporttery-parlay)",
}
TTG_LABEL = {0: "0球", 1: "1球", 2: "2球", 3: "3球",
             4: "4球", 5: "5球", 6: "6球", 7: "7+球"}


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def devig(pairs):
    """pairs=[(label, sp)] → {label: 归一化概率}。去掉水位，得到市场隐含概率。"""
    inv = {lab: 1.0 / sp for lab, sp in pairs if sp > 1}
    if len(inv) < 2:
        raise ValueError(f"有效赔率不足：{pairs}")
    total = sum(inv.values())
    return {lab: p / total for lab, p in inv.items()}


def fetch_matches() -> dict:
    """抓赛程 + 胜平负 SP，返回 {match_id: match dict}。"""
    url = f"{API}/getMatchListV1.qry?clientCode=3001"
    data = _get_json(url)
    matches = {}
    for day in data["value"]["matchInfoList"]:
        for m in day.get("subMatchList", []) or []:
            odds = {o["poolCode"]: o for o in (m.get("oddsList") or [])}
            had = odds.get("HAD")  # 胜平负
            try:
                h, d, a = float(had["h"]), float(had["d"]), float(had["a"])
            except (TypeError, ValueError, KeyError):
                continue
            matches[m["matchId"]] = {
                "id": m["matchId"],
                "num": m["matchNumStr"],
                "league": m["leagueAbbName"],
                "home": m["homeTeamAbbName"],
                "away": m["awayTeamAbbName"],
                "spf_sp": {"主": h, "平": d, "客": a},
                "ttg_sp": {},
            }
    return matches


def fetch_ttg(matches: dict) -> None:
    """逐场抓进球数 8 档 SP，写回 matches[*]['ttg_sp']。"""
    for mid, m in matches.items():
        try:
            data = _get_json(f"{API}/getFixedBonusV1.qry?matchId={mid}")
            ttg = max(data["value"]["oddsHistory"]["ttgList"],
                      key=lambda x: (x.get("updateDate", ""), x.get("updateTime", "")))
            sp = {}
            for i in range(8):
                v = ttg.get(f"s{i}")
                if v and float(v) > 1:
                    sp[i] = float(v)
            if len(sp) >= 4:
                m["ttg_sp"] = sp
        except Exception as exc:  # 单场失败不致命
            print(f"  [warn] {m['num']} 进球数抓取失败：{exc}", file=sys.stderr)
        time.sleep(0.15)  # 礼貌限速


def build_candidates(matches: dict) -> list:
    """展开成扁平候选列表。每个候选 sps=该腿所选各档 SP（双选=2 档=2 注），p=覆盖概率。"""
    cands = []
    for m in matches.values():
        base = {"match_id": m["id"], "num": m["num"], "match": f"{m['home']}vs{m['away']}"}
        p = devig(list(m["spf_sp"].items()))
        for lab, sp in m["spf_sp"].items():
            cands.append({**base, "play": "胜平负", "opt": lab, "sps": [sp], "p": p[lab]})
        # 热门不败双选：市场热门一侧 + 平
        fav = min(("主", "客"), key=lambda k: m["spf_sp"][k])
        cands.append({**base, "play": "不败", "opt": f"{fav}+平",
                      "sps": [m["spf_sp"][fav], m["spf_sp"]["平"]], "p": p[fav] + p["平"]})
        # 进球数：所有相邻双档（g 与 g+1）都作候选，由组票门槛筛
        if m["ttg_sp"]:
            tp = devig(list(m["ttg_sp"].items()))
            for g in range(7):
                if g in tp and (g + 1) in tp:
                    cands.append({**base, "play": "进球数",
                                  "opt": f"{TTG_LABEL[g]}+{TTG_LABEL[g + 1]}",
                                  "sps": [m["ttg_sp"][g], m["ttg_sp"][g + 1]],
                                  "p": tp[g] + tp[g + 1]})
    return cands


def best_parlays(cands: list, form: str, min_sp: float, top: int) -> None:
    pools = {k: [c for c in cands if c["play"] == k] for k in ("胜平负", "不败", "进球数")}

    def parlay(pool_a, pool_b, title):
        rows = []
        for a in pool_a:
            for b in pool_b:
                if a["match_id"] == b["match_id"]:
                    continue  # 必须跨场
                notes = len(a["sps"]) * len(b["sps"])
                worst = min(a["sps"]) * min(b["sps"])
                # 单式：最差 SP≥min_sp；双选：最差命中也须回本（SP连乘≥注数）
                if worst < (min_sp if notes == 1 else notes):
                    continue
                rows.append({"a": a, "b": b, "notes": notes, "worst": worst,
                             "best": max(a["sps"]) * max(b["sps"]), "p": a["p"] * b["p"]})
        rows.sort(key=lambda r: -r["p"])
        print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")
        if not rows:
            print("无可行组合（门槛不过）。本日该形态=空仓。")
            return
        for i, r in enumerate(rows[:top], 1):
            a, b = r["a"], r["b"]

            def leg(c):
                return f"{c['num']}·{c['play']}{c['opt']}({'/'.join(f'{s:.2f}' for s in c['sps'])})"

            cost = r["notes"] * 2
            lo, hi = r["worst"] * 2, r["best"] * 2  # 竞彩 SP 已含返奖率，奖金=2元×SP连乘
            print(f"#{i} {leg(a)} × {leg(b)}")
            print(f"   {a['match']}  +  {b['match']}")
            print(f"   联合中奖={r['p'] * 100:.1f}%｜本金={cost}元（{r['notes']}注）｜"
                  f"命中返还={lo:.2f}～{hi:.2f}元｜净={lo - cost:+.2f}～{hi - cost:+.2f}元")
        print("推荐=第1组（规则：过门槛 + 联合中奖最高；非正期望承诺）")

    if form in ("spf-spf", "both"):
        parlay(pools["胜平负"], pools["胜平负"], "形态1：胜平负 × 胜平负（跨场）")
    if form in ("spf-ttg", "both"):
        parlay(pools["胜平负"], pools["进球数"], "形态2：胜平负 × 进球数双选（2注，最差命中须回本）")
    if form in ("fav-ttg", "both"):
        parlay(pools["不败"], pools["进球数"], "形态3：热门不败双选 × 进球数双选（4注，最差命中须回本）")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--form", choices=["spf-spf", "spf-ttg", "fav-ttg", "both"], default="spf-spf",
                   help="票面形态，默认 spf-spf（胜平负×胜平负）；ttg/both 须显式指定")
    p.add_argument("--min-sp", type=float, default=2.0,
                   help="最低合计 SP（默认 2.00，低于此中了易亏）")
    p.add_argument("--top", type=int, default=5, help="每形态展示前 N 组")
    p.add_argument("--no-ttg", action="store_true", help="跳过进球数抓取（更快）")
    args = p.parse_args(argv)

    print("抓取竞彩赛程与胜平负 SP ...")
    matches = fetch_matches()
    if not matches:
        print("未抓到任何在售场次（可能非销售时段或接口变更）")
        return 1
    print(f"在售场次={len(matches)}")

    if args.form != "spf-spf" and not args.no_ttg:
        print("逐场抓取进球数 SP ...")
        fetch_ttg(matches)

    cands = build_candidates(matches)
    spf_n = sum(1 for c in cands if c["play"] == "胜平负")
    ttg_n = sum(1 for c in cands if c["play"] == "进球数")
    print(f"候选选项：胜平负 {spf_n} 个，进球数双选 {ttg_n} 个")

    best_parlays(cands, args.form, args.min_sp, args.top)

    def avg_rate(key):
        rates = [1 / sum(1 / v for v in m[key].values()) for m in matches.values() if m[key]]
        return sum(rates) / len(rates) if rates else None

    spf_r, ttg_r = avg_rate("spf_sp"), avg_rate("ttg_sp")
    print("\n" + "-" * 72)
    rate_txt = f"胜平负×胜平负≈{spf_r * spf_r * 100:.0f}%"
    if ttg_r:
        rate_txt += f"｜×进球数≈{spf_r * ttg_r * 100:.0f}%"
    print(f"提示：今日二串一返奖率 {rate_txt}，长期结构为负；概率=市场隐含（devig），非预测保证。")
    print("      出票前请临场复核 SP，SP 会随投注量变动。仅供娱乐，理性购彩。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
