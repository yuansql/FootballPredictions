#!/usr/bin/env python3
"""价值档：按 EV 挑选竞彩二串一；无合格二串一时回退到单关。

CSV 列：match,option,sp,p_model,direction[,calibration]（p_model 必须是独立模型或样本外校准概率，不填目标 SP 混合值）
- 普通 SPF：sp 与 p_model 各填一个数。
- 小球相邻档：sp 与 p_model 都按选项顺序用 / 分隔，例如 3.4/3.5 与 0.18/0.21。
- calibration=verified 表示概率来自已通过样本外验证的版本；缺省按初筛估值标记。
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import sys
from pathlib import Path

LOCK_DIRS = frozenset({'锁主', '锁客', '锁平'})
SPF_OPTS = frozenset({'主胜', '平', '客胜'})
HANDICAP_OPTS = frozenset({'让胜', '让平', '让负'})
SMALL_OPTS = frozenset({'0球+1球', '1球+2球'})


def _number(value, name, *, low=0.0, high=None, low_inclusive=True):
    number = float(value)
    ok_low = number >= low if low_inclusive else number > low
    if not math.isfinite(number) or not ok_low or (high is not None and number > high):
        raise ValueError(f'{name} 数值无效：{value!r}')
    return number


def _split_numbers(raw, count, name):
    parts = [part.strip() for part in str(raw or '').split('/')]
    if len(parts) != count:
        raise ValueError(f'{name} 须提供 {count} 个数并用 / 分隔：{raw!r}')
    return parts


def load_options(path: Path):
    rows, skipped = [], []
    with open(path, newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        required = {'match', 'option', 'sp', 'p_model', 'direction'}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f'候选 CSV 必须含列：{", ".join(sorted(required))}')
        for row in reader:
            match = (row.get('match') or '?').strip()
            option = (row.get('option') or '').strip()
            direction = (row.get('direction') or '').strip()
            if not ((direction in LOCK_DIRS and option in (SPF_OPTS | HANDICAP_OPTS))
                    or (direction == '观望' and (option in SMALL_OPTS or option == '让平'))):
                skipped.append(f'{match}·{direction or "空"}/{option or "空"}')
                continue

            count = 2 if option in SMALL_OPTS else 1
            sp_parts = _split_numbers(row.get('sp'), count, f'{match} SP')
            p_parts = _split_numbers(row.get('p_model'), count, f'{match} p_model')
            sps = tuple(_number(value, f'{match} SP', low=1.0, low_inclusive=False)
                        for value in sp_parts)
            probs = tuple(_number(value, f'{match} p_model', high=1.0)
                          for value in p_parts)
            if sum(probs) > 1 + 1e-9:
                raise ValueError(f'{match} 小球选项概率之和不得超过 1：{probs}')

            expected_return = sum(prob * sp for prob, sp in zip(probs, sps))
            leg_ev = expected_return / count - 1
            if leg_ev <= 0:
                skipped.append(f'{match}·{option}（EV={leg_ev * 100:+.1f}%）')
                continue

            calibration = (row.get('calibration') or 'preliminary').strip().lower()
            value_state = '样本外验证正期望' if calibration == 'verified' else '初筛正期望'
            rows.append({
                'match': match,
                'option': option,
                'direction': direction,
                'sps': sps,
                'probs': probs,
                'sp_display': '/'.join(f'{sp:g}' for sp in sps),
                'p_display': '/'.join(f'{prob:.4f}' for prob in probs),
                'cover_p': sum(probs),
                'stake_units': count,
                'leg_ev': leg_ev,
                'leg_return_factor': expected_return / count,
                'value_state': value_state,
            })
    if skipped:
        print('未入票候选：' + '；'.join(skipped))
    return rows


def best_combo(rows, min_sp=2.0):
    combos = []
    for a, b in itertools.combinations(rows, 2):
        if a['match'] == b['match']:
            continue
        total_sp_floor = min(a['sps']) * min(b['sps'])
        if total_sp_floor < min_sp:
            continue
        stake_units = a['stake_units'] * b['stake_units']
        expected_return = (
            a['leg_return_factor'] * b['leg_return_factor'] * stake_units
        )
        ev = expected_return / stake_units - 1
        combos.append({
            'legs': (a, b),
            'sp_floor': total_sp_floor,
            'stake_units': stake_units,
            'joint_cover_p': a['cover_p'] * b['cover_p'],
            'expected_return': expected_return,
            'ev': ev,
            'value_state': '样本外验证正期望'
                if all(x['value_state'] == '样本外验证正期望' for x in (a, b))
                else '初筛正期望',
        })
    return sorted(combos, key=lambda combo: (combo['ev'], combo['joint_cover_p']), reverse=True)


def _print_leg(row):
    return (f"{row['match']}·{row['option']}({row['sp_display']})"
            f"[p={row['p_display']}, EV={row['leg_ev'] * 100:+.1f}%]")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, help='候选 CSV')
    parser.add_argument('--min-sp', type=float, default=2.0, help='二串一最低 SP 乘积，默认 2.00')
    args = parser.parse_args(argv)
    if not math.isfinite(args.min_sp) or args.min_sp <= 1:
        parser.error('--min-sp 必须是大于 1 的有限数')

    try:
        rows = load_options(args.csv)
    except (OSError, ValueError) as exc:
        print(f'错误：{exc}', file=sys.stderr)
        return 2

    combos = best_combo(rows, args.min_sp)
    if combos:
        chosen = combos[0]
        a, b = chosen['legs']
        print(f'价值={a["match"]}·{a["option"]}({a["sp_display"]}) × '
              f'{b["match"]}·{b["option"]}({b["sp_display"]})')
        print(f'价值状态={chosen["value_state"]}｜SP下限乘积={chosen["sp_floor"]:.2f}'
              f'｜联合覆盖概率={chosen["joint_cover_p"] * 100:.1f}%'
              f'｜整单EV={chosen["ev"] * 100:+.1f}%｜票面注数={chosen["stake_units"]}')
        return 0

    if rows:
        chosen = max(rows, key=lambda row: (row['leg_ev'], row['cover_p']))
        print(f'价值=单关·{chosen["match"]}·{chosen["option"]}({chosen["sp_display"]})')
        print(f'价值状态={chosen["value_state"]}｜方向={chosen["direction"]}'
              f'｜p={chosen["p_display"]}｜EV={chosen["leg_ev"] * 100:+.1f}%')
        print('回退原因=没有满足不同场次与最低SP条件的正期望二串一')
        return 0

    print('价值=空仓｜原因=没有可买且EV为正的合格候选')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
