#!/usr/bin/env python3
"""按联赛做时间前推，用进球 Log loss 选择收缩参数 k。

只用已经结束的往季赛果。每场预测只看该场之前的比赛。
没有足够样本时不输出可用 k。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

CANDIDATES = (1, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32)
MIN_EVAL = 120
LEAGUE_NAMES = {
    "E0": "英超",
    "E1": "英冠",
    "SP1": "西甲",
    "I1": "意甲",
    "D1": "德甲",
    "F1": "法甲",
    "P1": "葡超",
    "N1": "荷甲",
}


def parse_date(value):
    value = (value or "").strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"无法解析日期: {value}")


def load_matches(paths):
    rows = []
    for path in paths:
        with Path(path).open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            for raw in reader:
                if not raw.get("HomeTeam") or raw.get("FTHG") in (None, ""):
                    continue
                rows.append({
                    "date": parse_date(raw["Date"]),
                    "home": raw["HomeTeam"].strip(),
                    "away": raw["AwayTeam"].strip(),
                    "hg": int(raw["FTHG"]),
                    "ag": int(raw["FTAG"]),
                    "div": (raw.get("Div") or "").strip(),
                })
    rows.sort(key=lambda item: (item["date"], item["home"], item["away"]))
    return rows


def shrink(team_rate, league_rate, n, k):
    return (team_rate * n + league_rate * k) / (n + k)


def poisson_log_loss(goals, lam):
    lam = max(float(lam), 1e-6)
    goals = int(goals)
    return lam - goals * math.log(lam) + math.lgamma(goals + 1)


def rate(total, n, fallback):
    return fallback if n <= 0 else total / n


def walk_loss(matches, k, warmup=40):
    home_gf = defaultdict(float)
    home_ga = defaultdict(float)
    home_n = defaultdict(int)
    away_gf = defaultdict(float)
    away_ga = defaultdict(float)
    away_n = defaultdict(int)
    league_home_goals = 0.0
    league_away_goals = 0.0
    league_n = 0
    losses = []

    for index, match in enumerate(matches):
        if league_n > 0:
            league_home = league_home_goals / league_n
            league_away = league_away_goals / league_n
        else:
            league_home = 1.4
            league_away = 1.1

        n_h = home_n[match["home"]]
        n_a = away_n[match["away"]]
        gf_h = rate(home_gf[match["home"]], n_h, league_home)
        ga_h = rate(home_ga[match["home"]], n_h, league_away)
        gf_a = rate(away_gf[match["away"]], n_a, league_away)
        ga_a = rate(away_ga[match["away"]], n_a, league_home)

        adj_gf_h = shrink(gf_h, league_home, n_h, k)
        adj_ga_h = shrink(ga_h, league_away, n_h, k)
        adj_gf_a = shrink(gf_a, league_away, n_a, k)
        adj_ga_a = shrink(ga_a, league_home, n_a, k)
        if league_home <= 0 or league_away <= 0:
            lam_h = max(league_home, 1e-6)
            lam_a = max(league_away, 1e-6)
        else:
            lam_h = league_home * (adj_gf_h / league_home) * (adj_ga_a / league_home)
            lam_a = league_away * (adj_gf_a / league_away) * (adj_ga_h / league_away)

        if index >= warmup and league_n >= warmup:
            losses.append(
                poisson_log_loss(match["hg"], lam_h) + poisson_log_loss(match["ag"], lam_a)
            )

        home_gf[match["home"]] += match["hg"]
        home_ga[match["home"]] += match["ag"]
        home_n[match["home"]] += 1
        away_gf[match["away"]] += match["ag"]
        away_ga[match["away"]] += match["hg"]
        away_n[match["away"]] += 1
        league_home_goals += match["hg"]
        league_away_goals += match["ag"]
        league_n += 1

    if not losses:
        return None, 0
    return sum(losses) / len(losses), len(losses)


def fit_league(matches, candidates=CANDIDATES):
    scored = []
    for k in candidates:
        loss, n_eval = walk_loss(matches, k)
        if loss is None:
            continue
        scored.append({"k": k, "log_loss": loss, "n_eval": n_eval})
    if not scored or scored[0]["n_eval"] < MIN_EVAL:
        return {
            "usable": False,
            "reason": f"可评估场次不足 {MIN_EVAL}",
            "n_matches": len(matches),
            "candidates": scored,
        }
    best = min(scored, key=lambda item: (item["log_loss"], item["k"]))
    return {
        "usable": True,
        "k": best["k"],
        "log_loss": best["log_loss"],
        "n_eval": best["n_eval"],
        "n_matches": len(matches),
        "candidates": scored,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seasons", default="2425,2526")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    seasons = [item.strip() for item in args.seasons.split(",") if item.strip()]
    leagues = {}
    for code, name in LEAGUE_NAMES.items():
        paths = [data_dir / f"{season}_{code}.csv" for season in seasons]
        missing = [str(path) for path in paths if not path.is_file()]
        if missing:
            leagues[code] = {
                "name": name,
                "usable": False,
                "reason": "缺往季赛果: " + ", ".join(missing),
            }
            continue
        result = fit_league(load_matches(paths))
        result["name"] = name
        result["seasons"] = seasons
        result["source"] = "football-data.co.uk"
        leagues[code] = result

    payload = {
        "method": "time-forward goal log loss",
        "candidates": list(CANDIDATES),
        "min_eval": MIN_EVAL,
        "note": "只可使用 usable=true 的联赛 k。未列入的联赛继续标无法可靠估算。",
        "leagues": leagues,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    usable = [code for code, item in leagues.items() if item.get("usable")]
    print(f"wrote {out} usable={','.join(usable) or 'none'}")


if __name__ == "__main__":
    main()
