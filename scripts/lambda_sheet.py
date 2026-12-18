#!/usr/bin/env python3
"""由联赛基准、主客场进失球率和已验证的收缩参数计算 λ。"""
from __future__ import annotations

import argparse
import math


def _finite(name, value, *, minimum=0.0, strict=False):
    value = float(value)
    valid = math.isfinite(value) and (value > minimum if strict else value >= minimum)
    if not valid:
        op = '大于' if strict else '不小于'
        raise ValueError(f'{name} 须为有限数且{op} {minimum}，得到 {value}')
    return value


def shrink(team_rate, league_rate, n, k):
    """将球队场均率按 n/(n+k) 权重向联赛均值收缩。"""
    return (team_rate * n + league_rate * k) / (n + k)


def calculate(args):
    league_home = _finite('--league-home', args.league_home, strict=True)
    league_away = _finite('--league-away', args.league_away, strict=True)
    n_home = _finite('--n-h', args.n_h)
    n_away = _finite('--n-a', args.n_a)
    k = _finite('--k', args.k, strict=True)

    gf_home = _finite('--gf-h', args.gf_h)
    ga_home = _finite('--ga-h', args.ga_h)
    gf_away = _finite('--gf-a', args.gf_a)
    ga_away = _finite('--ga-a', args.ga_a)

    adj_gf_home = shrink(gf_home, league_home, n_home, k)
    adj_ga_home = shrink(ga_home, league_away, n_home, k)
    adj_gf_away = shrink(gf_away, league_away, n_away, k)
    adj_ga_away = shrink(ga_away, league_home, n_away, k)

    att_home = adj_gf_home / league_home
    def_home = adj_ga_home / league_away
    att_away = adj_gf_away / league_away
    def_away = adj_ga_away / league_home
    lambda_home = league_home * att_home * def_away
    lambda_away = league_away * att_away * def_home
    return {
        'adjusted_rates': (adj_gf_home, adj_ga_home, adj_gf_away, adj_ga_away),
        'strengths': (att_home, def_home, att_away, def_away),
        'lambdas': (lambda_home, lambda_away),
        'samples': (n_home, n_away),
        'k': k,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--league-home', required=True, type=float, help='联赛主场场均进球')
    parser.add_argument('--league-away', required=True, type=float, help='联赛客场场均进球')
    parser.add_argument('--gf-h', required=True, type=float, help='主队本赛季主场场均进球')
    parser.add_argument('--ga-h', required=True, type=float, help='主队本赛季主场场均失球')
    parser.add_argument('--n-h', required=True, type=int, help='主队本赛季主场样本数')
    parser.add_argument('--gf-a', required=True, type=float, help='客队本赛季客场场均进球')
    parser.add_argument('--ga-a', required=True, type=float, help='客队本赛季客场场均失球')
    parser.add_argument('--n-a', required=True, type=int, help='客队本赛季客场样本数')
    parser.add_argument('--k', default=6.0, type=float,
                        help='由过往赛季时间前推验证确定的收缩强度；无验证值时用默认 6，结果标初步估值·默认k')
    args = parser.parse_args(argv)
    result = calculate(args)
    gf_h, ga_h, gf_a, ga_a = result['adjusted_rates']
    att_h, def_h, att_a, def_a = result['strengths']
    lam_h, lam_a = result['lambdas']
    n_h, n_a = result['samples']

    print(f'n_H={n_h:g}｜n_A={n_a:g}｜k={result["k"]:g}（非验证值即为初步估值·默认k）')
    print(f'调整后率：H进={gf_h:.3f}｜H失={ga_h:.3f}｜A进={gf_a:.3f}｜A失={ga_a:.3f}')
    print(f'att_H={att_h:.3f}｜def_H={def_h:.3f}｜att_A={att_a:.3f}｜def_A={def_a:.3f}')
    print(f'λ_H={lam_h:.4f}｜λ_A={lam_a:.4f}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
