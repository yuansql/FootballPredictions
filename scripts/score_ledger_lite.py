#!/usr/bin/env python3
"""一行账本打分器：读 pred-ledger.csv，输出累计校准指标、研究二串一/求中奖票真实中奖率与排雷对比。

账本列：date,match,lam_h,lam_a,pH,pD,pA,consH,consD,consA,direction,pick,sp_taken,ev,cons_ev,ticket,score,note
  [,mkt_pH,mkt_pD,mkt_pA,veto,mkt_pick,mkt_sp]
- 可一次传多个 csv 合并打分。
- score 形如 1-3；空 score 的行跳过计分；没有 pH 的行（只记求中奖票腿）不进模型打分。
- pick 支持：主胜/平/客胜/让胜±N/让平±N/让负±N；空或 无 表示该场无研究选项。
仅作复盘诊断，n<30 时不输出任何规则调整建议。
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probability_model import brier_score, log_loss  # noqa: E402

HANDICAP_RESULT = {'让胜': 0, '让平': 1, '让负': 2}


def outcome_index(score):
    home, away = (int(x) for x in score.strip().split('-'))
    return 0 if home > away else 1 if home == away else 2


def pick_won(pick, score):
    home, away = (int(x) for x in score.strip().split('-'))
    if pick in ('主胜', '平', '客胜'):
        return outcome_index(score) == {'主胜': 0, '平': 1, '客胜': 2}[pick]
    if pick.startswith('让'):
        side = pick[:2]
        line = int(pick[2:])
        adjusted = home + line - away
        idx = 0 if adjusted > 0 else 1 if adjusted == 0 else 2
        return idx == HANDICAP_RESULT[side]
    raise ValueError(f'无法解析 pick={pick!r}')


SPF_LABEL = {'主胜': 0, '主': 0, '平': 1, '客胜': 2, '客': 2}


def market_leg(pick, sps, score):
    """求中奖票腿：pick=客胜 / 主+平 / 2球+3球，sps=1.31 或 1.18/5.35 → (注数, 命中SP或None)。"""
    home, away = (int(x) for x in score.strip().split('-'))
    opts = re.split(r'(?<=球)\+', pick) if pick.endswith('球') else pick.split('+')
    sps = [float(s) for s in sps.split('/')]
    if len(opts) != len(sps):
        raise ValueError(f'mkt_pick={pick!r} 与 mkt_sp 档数不一致')
    for opt, sp in zip(opts, sps):
        if opt.endswith('球'):
            hit = home + away >= 7 if opt == '7+球' else home + away == int(opt[:-1])
        else:
            hit = outcome_index(score) == SPF_LABEL[opt]
        if hit:
            return len(opts), sp
    return len(opts), None


def load(paths):
    rows = []
    for path in paths:
        with open(path, newline='', encoding='utf-8-sig') as fh:
            rows.extend(csv.DictReader(fh))
    all_scored = [r for r in rows if (r.get('score') or '').strip()]
    return all_scored, [r for r in all_scored if (r.get('pH') or '').strip()]


def report_research_ticket(all_scored):
    """ticket=是 且有 pick/sp 的腿，按日凑成研究二串一复盘（V17.4.109）。"""
    by_date = {}
    for r in all_scored:
        if (r.get('ticket') or '').strip() == '是' and (r.get('pick') or '').strip():
            by_date.setdefault(r['date'], []).append(r)
    days = won = 0
    staked = returned = 0.0
    for date, legs in sorted(by_date.items()):
        if len(legs) != 2:
            print(f'{date} 研究票腿数={len(legs)}，不是二串一，跳过')
            continue
        a, b = legs
        try:
            sp_a, sp_b = float(a['sp_taken']), float(b['sp_taken'])
            hit = pick_won(a['pick'].strip(), a['score']) and pick_won(b['pick'].strip(), b['score'])
        except (TypeError, ValueError) as exc:
            print(f'{date} 研究票无法计分：{exc}')
            continue
        days += 1
        won += bool(hit)
        staked += 2.0
        returned += sp_a * sp_b * 2 if hit else 0.0
    if days:
        print(f'研究二串一真实中奖={won}/{days}（{won / days * 100:.0f}%）｜本金={staked:.0f} '
              f'返还={returned:.2f}｜ROI={(returned - staked) / staked * 100:+.1f}%')


def report_market_ticket(all_scored):
    by_date = {}
    for r in all_scored:
        if (r.get('mkt_pick') or '').strip():
            by_date.setdefault(r['date'], []).append(r)
    days = won = 0
    staked = returned = 0.0
    for date, legs in sorted(by_date.items()):
        if len(legs) != 2:
            print(f'{date} 求中奖票腿数={len(legs)}，不是二串一，跳过')
            continue
        (na, sa), (nb, sb) = (market_leg(r['mkt_pick'].strip(), r['mkt_sp'], r['score']) for r in legs)
        ok = sa is not None and sb is not None
        days += 1
        won += ok
        staked += 2 * na * nb
        returned += sa * sb * 2 if ok else 0
    if days:
        print(f'求中奖票真实中奖={won}/{days}（{won / days * 100:.0f}%）｜本金={staked:.0f} '
              f'返还={returned:.2f}｜ROI={(returned - staked) / staked * 100:+.1f}%')

    flagged, clean = [0, 0], [0, 0]
    for r in all_scored:
        veto = (r.get('veto') or '').strip()
        if not veto or not (r.get('mkt_pH') or '').strip():
            continue
        fav = '主胜' if float(r['mkt_pH']) >= float(r['mkt_pA']) else '客胜'
        bucket = clean if veto == '无' else flagged
        bucket[0] += 1
        bucket[1] += pick_won(fav, r['score'])
    if flagged[0] or clean[0]:
        def rate(b):
            return f'{b[1]}/{b[0]}' + (f'（{b[1] / b[0] * 100:.0f}%）' if b[0] else '')
        print(f'排雷：有雷场热门胜={rate(flagged)}｜无雷场热门胜={rate(clean)}'
              f'（合计<30 只看不改规则）')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('ledger', type=Path, nargs='+')
    args = p.parse_args(argv)
    all_scored, scored = load(args.ledger)
    if not all_scored:
        print('账本中没有已填 score 的行')
        return 1
    report_research_ticket(all_scored)
    report_market_ticket(all_scored)
    if not scored:
        return 0

    briers, losses, hits = [], [], 0
    for r in scored:
        probs = (float(r['pH']), float(r['pD']), float(r['pA']))
        idx = outcome_index(r['score'])
        briers.append(brier_score(probs, idx))
        losses.append(log_loss(probs, idx))
        if max(range(3), key=lambda i: probs[i]) == idx:
            hits += 1
    n = len(scored)
    print(f'已记分场次={n}｜单选命中={hits}/{n}（{hits / n * 100:.0f}%）')
    print(f'平均 Brier={sum(briers) / n:.3f}（均匀基线 0.667）｜平均 LogLoss={sum(losses) / n:.3f}（基线 1.099）')

    with_mkt = [r for r in scored if (r.get('mkt_pH') or '').strip()]
    if with_mkt:
        mb = ml = sb = sl = 0.0
        for r in with_mkt:
            idx = outcome_index(r['score'])
            model = (float(r['pH']), float(r['pD']), float(r['pA']))
            market = (float(r['mkt_pH']), float(r['mkt_pD']), float(r['mkt_pA']))
            sb += brier_score(model, idx); sl += log_loss(model, idx)
            mb += brier_score(market, idx); ml += log_loss(market, idx)
        k = len(with_mkt)
        print(f'同批 {k} 场对比市场去水：模型 Brier={sb / k:.3f}/LogLoss={sl / k:.3f}'
              f'｜市场 Brier={mb / k:.3f}/LogLoss={ml / k:.3f}')

    if n < 30:
        print(f'提示：n={n}<30，不输出任何规则调整建议；攒够样本再谈校准结论。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
