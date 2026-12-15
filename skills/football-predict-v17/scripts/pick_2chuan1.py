#!/usr/bin/env python3
"""研究二串一组票器（V17.4.129）。

从当日研究候选里枚举跨场组合，输出「合计 SP≥2.00 且联合命中最高」的一组。

输入 CSV（utf-8，含表头）：
  match,option,sp,p_model,direction[,cons_p]
示例：
  周四001马赛vs塞尔塔,主胜,1.80,0.618,锁主,0.479
  周四005某场,1球+2球,3.40/3.50,0.55,观望,0.42

规则：
  1. **候选硬闸（V17.4.129）**：
     - `锁主|锁客|锁平` + 胜平负单选（主胜/平/客胜）；
     - 或 `观望` + 小球双档 `0球+1球` / `1球+2球`（sp 用 `/` 写两档）。
     - `主不败|客不败` 一律剔除。缺 direction → 报错。
  2. 两腿必须来自不同场次；
  3. 合计 SP：锁腿用单 SP；小球腿用两档 **较低** SP 与另一腿相乘，须 ≥ 2.00；
     小球腿按 **2 注** 计本金（打印注明）。
  4. 默认按 p_model 乘积最高排序；`--rank cons` 用 cons_p。
  5. EV / 保守 EV 只记账，不作空仓闸。

宿主（写入 CSV 前）：打架场只能观望；小球须矩阵众数≤2、保守不顶 3+，且未触
性质否决（杯赛/大轮换、单侧样本场均进≥1.8、后防塌方）。本脚本不判性质。
V17.4.127：只出研究票；市场对照已废止。
"""
from __future__ import annotations

import argparse
import csv
import itertools
import re
import sys
from pathlib import Path

LOCK_DIRS = frozenset({'锁主', '锁客', '锁平'})
SPF_OPTS = frozenset({'主胜', '平', '客胜'})
SMALL_OPTS = frozenset({'0球+1球', '1球+2球'})


def parse_sp_field(option: str, sp_raw: str):
    """Return (display, min_sp, n_notes)."""
    raw = (sp_raw or '').strip()
    if option in SMALL_OPTS:
        parts = [p.strip() for p in raw.split('/') if p.strip()]
        if len(parts) != 2:
            raise ValueError(f'小球腿 sp 须两档用/分隔，得到 {sp_raw!r}')
        sps = [float(x) for x in parts]
        if any(s <= 1 for s in sps):
            raise ValueError(f'非法小球 SP：{sp_raw!r}')
        return raw, min(sps), 2
    sp = float(raw)
    if sp <= 1:
        raise ValueError(f'非法 SP：{sp_raw!r}')
    return raw, sp, 1


def load_options(path: Path):
    rows = []
    skipped = []
    with open(path, newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or 'direction' not in reader.fieldnames:
            raise ValueError('候选 CSV 必须含 direction 列')
        for row in reader:
            direction = (row.get('direction') or '').strip()
            option = (row.get('option') or '').strip()
            match = (row.get('match') or '?').strip()
            ok = False
            if direction in LOCK_DIRS and option in SPF_OPTS:
                ok = True
            elif direction == '观望' and option in SMALL_OPTS:
                ok = True
            if not ok:
                skipped.append(f'{match}·{direction or "空"}/{option or "空"}')
                continue
            try:
                sp_disp, sp_min, n_notes = parse_sp_field(option, row['sp'])
            except ValueError as exc:
                raise ValueError(f'{match}: {exc}') from exc
            p_model = float(row['p_model'])
            if not 0 < p_model <= 1:
                raise ValueError(f'非法 p_model：{row}')
            cons_p = float(row['cons_p']) if (row.get('cons_p') or '').strip() else None
            if cons_p is not None and not 0 < cons_p <= 1:
                raise ValueError(f'非法 cons_p：{row}')
            rows.append({
                'match': match,
                'option': option,
                'sp': sp_min,
                'sp_disp': sp_disp,
                'n_notes': n_notes,
                'p_model': p_model,
                'cons_p': cons_p,
                'direction': direction,
            })
    if skipped:
        print(f'候选硬闸剔除：{", ".join(skipped)}')
    if len(rows) < 2:
        raise ValueError(
            f'合格候选不足 2 个（当前 {len(rows)}），研究二串一=空仓'
            '（V17.4.129：锁向SPF 或 观望小球）'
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
        stake_units = a['n_notes'] * b['n_notes']
        combos.append({
            'legs': (a, b),
            'total_sp': total_sp,
            'joint_model': joint_model,
            'joint_cons': joint_cons,
            'stake_units': stake_units,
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
        stake = f"｜注数={c['stake_units']}（本金按{c['stake_units']}×单注）" if c['stake_units'] > 1 else ''
        print(f"#{i} {a['match']}·{a['option']}({a['sp_disp']}) × {b['match']}·{b['option']}({b['sp_disp']})")
        print(f"   合计SP≥{c['total_sp']:.2f}（按较低档）｜联合命中(p_model)={c['joint_model'] * 100:.1f}%"
              f"{cons_hit}｜EV={c['ev'] * 100:+.1f}%{cons_ev}{stake}")

    rank_name = '联合p_model最高' if args.rank == 'model' else '联合保守命中最高'
    print(f"推荐组合=第1组｜规则=锁向SPF或观望小球+SP≥{args.min_sp:.2f}+{rank_name}"
          f"（EV/保守EV只记账，不作闸｜V17.4.129）")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
