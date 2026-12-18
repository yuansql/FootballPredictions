#!/usr/bin/env python3
"""2026-12-18 五场深拆：λ（k=6 默认）→ 比分矩阵 → p_model / p_market / p_final / EV。"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, '/Users/wumm/学习/AQQ/football-predict-v17/scripts')
import lambda_sheet as ls  # noqa: E402
import probability_model as pm  # noqa: E402

RAW = Path(__file__).parent
K = 6
parsed = json.loads((RAW / 'parsed.json').read_text())
calc = {}
for f, pools in (('calc.json', ('crs', 'hafu')), ('calc2.json', ('had', 'hhad', 'ttg'))):  # 每次请求只取自己 poolCode 的玩法
    for day in json.loads((RAW / f).read_text())['value']['matchInfoList']:
        for m in day['subMatchList']:
            calc.setdefault(m['matchNumStr'], {}).update({k: m[k] for k in pools})

def crs_options(crs):
    return {k: float(v) for k, v in crs.items() if k.startswith('s') and not k.endswith('f') and v not in ('', None)}


out = {}
for num in ['周五003', '周五004', '周五005', '周五006', '周五007']:
    p = parsed[num]
    b, hh, aa = p['base'], p['homeAtHome'], p['awayAtAway']
    args = SimpleNamespace(league_home=b['league_home'], league_away=b['league_away'],
                           gf_h=hh['gfpg'], ga_h=hh['gapg'], n_h=hh['n'],
                           gf_a=aa['gfpg'], ga_a=aa['gapg'], n_a=aa['n'], k=K)
    lam = ls.calculate(args)
    lh, la = lam['lambdas']
    mat = pm.score_matrix(lh, la)
    c = calc[num]
    had = [float(c['had'][x]) for x in 'hda']
    line = int(float(c['hhad']['goalLine']))
    hhad = [float(c['hhad'][x]) for x in 'hda']
    ttg = [float(c['ttg'][f's{i}']) for i in range(8)]

    p_had = pm.result_probabilities(mat)
    p_hh = pm.handicap_probabilities(mat, line)
    tg = pm.total_goals_probabilities(mat)
    p_ttg = tuple(tg[:7]) + (sum(tg[7:]),)

    res = {'match': f"{p['home']} vs {p['away']}", 'k': K, 'base': b, 'homeAtHome': hh, 'awayAtAway': aa,
           'lambda': (lh, la), 'top_scores': [(i, j, round(q, 4)) for i, j, q in pm.top_scores(mat, 6)], 'markets': {}}
    for name, pmod, odds, labels in (('HAD', p_had, had, ['主胜', '平', '客胜']),
                                     (f'HHAD({line:+d})', p_hh, hhad, ['让胜', '让平', '让负']),
                                     ('TTG', p_ttg, ttg, [f'{i}球' for i in range(7)] + ['7+球'])):
        mkt, fin, gap = pm.blend_with_market(pmod, odds)
        res['markets'][name] = {'gap': gap, 'rows': [
            {'opt': lab, 'sp': sp, 'p_model': pmv, 'p_market': mk, 'p_final': f,
             'p_be': pm.break_even_probability(sp), 'ev': pm.expected_value(f, sp)}
            for lab, sp, pmv, mk, f in zip(labels, odds, pmod, mkt, fin)]}

    # 比分：竞彩 31 项（含胜其他/平其他/负其他）全部去水
    crs = crs_options(c['crs'])
    m = mat['matrix']
    cov = sum(map(sum, m))
    listed = {(int(k[1:3]), int(k[4:6])) for k in crs if k[1:3].isdigit()}

    def cell(i, j):
        return m[i][j] / cov if i < len(m) and j < len(m[0]) else 0.0
    pmod_crs = {}
    for k in crs:
        if k[1:3].isdigit():
            pmod_crs[k] = cell(int(k[1:3]), int(k[4:6]))
    other = {'s1sh': lambda i, j: i > j, 's1sd': lambda i, j: i == j, 's1sa': lambda i, j: i < j}
    for k, f in other.items():
        if k in crs:
            pmod_crs[k] = sum(cell(i, j) for i in range(len(m)) for j in range(len(m[0])) if f(i, j) and (i, j) not in listed)
    keys = list(crs)
    mkt, fin, gap = pm.blend_with_market([pmod_crs[k] for k in keys], [crs[k] for k in keys])
    rows = [{'opt': k, 'sp': crs[k], 'p_model': pmod_crs[k], 'p_market': mk, 'p_final': f, 'ev': pm.expected_value(f, crs[k])}
            for k, mk, f in zip(keys, mkt, fin)]
    res['markets']['CRS'] = {'gap': gap, 'rows': sorted(rows, key=lambda r: -r['p_final'])}
    out[num] = res

(RAW.parent / 'model_out.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
for num, r in out.items():
    print(f"\n## {num} {r['match']}  λ={r['lambda'][0]:.3f}/{r['lambda'][1]:.3f}  top={r['top_scores'][:4]}")
    for name, mk in r['markets'].items():
        rows = mk['rows'] if name != 'CRS' else mk['rows'][:6]
        print(f"  {name} gap={mk['gap']:.3f}")
        for x in rows:
            print(f"    {x['opt']:<6} SP{x['sp']:<7} pm={x['p_model']:.3f} mk={x['p_market']:.3f} pf={x['p_final']:.3f} EV={x['ev']*100:+.1f}%")
