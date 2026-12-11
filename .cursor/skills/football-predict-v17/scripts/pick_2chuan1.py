#!/usr/bin/env python3
"""研究二串一组票器（V17.4.126）。

从当日研究候选里枚举跨场组合，输出「合计 SP≥2.00 且联合命中最高」的一组。

输入 CSV（utf-8，含表头）：
  match,option,sp,p_model,direction[,cons_p]
示例：
  周四001马赛vs塞尔塔,主胜,1.80,0.618,锁主,0.479

规则：
  1. **方向硬闸（V17.4.126）**：仅 `锁主|锁客|锁平` 可进；`主不败|客不败|观望` 剔除。
     缺 direction 列 → 报错（禁止无方向喂入）。锁腿不足 2 → 研究票空仓。
  2. 两腿必须来自不同场次；
  3. 合计 SP = sp1×sp2 须 ≥ 2.00（最低翻倍，可用 --min-sp 改）；
  4. 默认按 p_model1×p_model2（联合点估计命中）最高排序；
     --rank cons 时改按 cons_p 乘积（旧口径，偏保守）。
  5. EV / 保守 EV 只打印记账，**不作空仓闸**（V17.4.109）。

宿主取格须与 SKILL 一致：不败/观望写 `组票候选=不进`（账本仍可 pick+ticket=否）。
求中奖市场票仍用 scripts/market_parlay.py；共胆按 V17.4.111 禁双买（默认只留研究票）。
"""
from __future__ import annotations

import argparse
import csv
import itertools
import sys
from pathlib import Path

LOCK_DIRS = frozenset({'锁主', '锁客', '锁平'})


def load_options(path: Path):
    rows = []
    skipped = []
    with open(path, newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or 'direction' not in reader.fieldnames:
            raise ValueError('候选 CSV 必须含 direction 列（锁主|锁客|锁平）')
        for row in reader:
            direction = (row.get('direction') or '').strip()
            if direction not in LOCK_DIRS:
                skipped.append(f"{row.get('match', '?')}·{direction or '空'}")
                continue
            sp = float(row['sp'])
            p_model = float(row['p_model'])
            if sp <= 1 or not 0 < p_model <= 1:
                raise ValueError(f'非法行：{row}')
            cons_p = float(row['cons_p']) if (row.get('cons_p') or '').strip() else None
            if cons_p is not None and not 0 < cons_p <= 1:
                raise ValueError(f'非法 cons_p：{row}')
            rows.append({
                'match': row['match'].strip(),
                'option': row['option'].strip(),
                'sp': sp,
                'p_model': p_model,
                'cons_p': cons_p,
                'direction': direction,
            })
    if skipped:
        print(f'方向硬闸剔除（非锁）：{", ".join(skipped)}')
    if len(rows) < 2:
        raise ValueError(
            f'锁向候选不足 2 个（当前 {len(rows)}），研究二串一=空仓'
            '（V17.4.126：仅锁主|锁客|锁平可进）'
        )
    return rows


def best_combo(rows, min_sp=2.0, rank='model'):
    combos = []
    for a, b in itertools.combinations(rows, 2):
        if a['match'] == b['match']:
            continue
        total_sp = a['sp'] * b['sp']
        if total_sp < min_sp:
            continue
        joint_model = a['p_model'] * b['p_model']
        joint_cons = (
            a['cons_p'] * b['cons_p']
            if a['cons_p'] is not None and b['cons_p'] is not None
            else None
        )
        combos.append({
            'legs': (a, b),
            'total_sp': total_sp,
            'joint_model': joint_model,
            'joint_cons': joint_cons,
            'ev': joint_model * total_sp - 1,
            'cons_ev': (joint_cons * total_sp - 1) if joint_cons is not None else None,
        })
    if rank == 'cons':
        def key(c):
            return (c['joint_cons'] is not None, c['joint_cons'] or 0.0)
    else:
        def key(c):
            return c['joint_model']
    return sorted(combos, key=key, reverse=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path, help='候选选项 CSV（须含 direction）')
    p.add_argument('--min-sp', type=float, default=2.0, help='最低合计 SP，默认 2.00')
    p.add_argument('--top', type=int, default=5, help='展示前 N 组')
    p.add_argument('--rank', choices=('model', 'cons'), default='model',
                   help='排序键：model=联合 p_model（默认）；cons=联合保守 P')
    args = p.parse_args(argv)

    try:
        rows = load_options(args.csv)
    except ValueError as exc:
        msg = str(exc)
        if '空仓' in msg:
            print(msg)
            return 1
        print(f'错误：{msg}', file=sys.stderr)
        return 2

    if args.rank == 'cons' and any(r['cons_p'] is None for r in rows):
        print('错误：--rank cons 要求每行都有 cons_p', file=sys.stderr)
        return 2

    combos = best_combo(rows, args.min_sp, args.rank)
    if not combos:
        print(f'无可行组合：没有任何跨场组合满足合计SP≥{args.min_sp:.2f}，本日研究二串一=空仓')
        return 1

    for i, c in enumerate(combos[: args.top], 1):
        a, b = c['legs']
        cons_hit = (
            f"｜联合保守命中={c['joint_cons'] * 100:.1f}%"
            if c['joint_cons'] is not None else ''
        )
        cons_ev = (
            f"｜保守EV={c['cons_ev'] * 100:+.1f}%"
            if c['cons_ev'] is not None else ''
        )
        print(f"#{i} {a['match']}·{a['option']}({a['sp']}) × {b['match']}·{b['option']}({b['sp']})")
        print(f"   合计SP={c['total_sp']:.2f}｜联合命中(p_model)={c['joint_model'] * 100:.1f}%"
              f"{cons_hit}｜EV={c['ev'] * 100:+.1f}%{cons_ev}")

    rank_name = '联合p_model最高' if args.rank == 'model' else '联合保守命中最高'
    print(f"推荐组合=第1组｜规则=仅锁向+SP≥{args.min_sp:.2f}+{rank_name}"
          f"（EV/保守EV只记账，不作闸｜V17.4.126）")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
