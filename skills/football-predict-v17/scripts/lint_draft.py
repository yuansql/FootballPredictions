#!/usr/bin/env python3
"""
lint_draft.py — V18 日稿 lint（V18 前硬规则仅供历史回放）

功能：
1. lint_low_structure_weld — 扫描 draw_priority 场是否焊死倾向
2. lint_02_atom_text — 检查 02 对外句面是否含「防平」硬焊措辞
3. lint_02_must_direction — 验证每场方向原子必给（4.22.3；4.52 研究板可观望）
4. lint_lean_pack — 验证倾向 ∈ 允许集（4.22.4）
5. lint_exclude_three_step — 验证 排除|剩余|二次 固定行（4.27）
6. lint_exclude_intel_gate — 排除三件套：排胜负边须硬情报或盘口质疑（4.31）
7. lint_seasoning_pack — 佐料整包：可介入须见初盘+水位（4.32/4.50 类型诚实）
8. lint_euro_deep_away — 欧战深盘客：欧战场锁客须见闸行（4.33）
9. lint_dual_debut_lock — 双新军锁主：双新军叙事+锁主须见闸行（4.33）
10. lint_summary_table — 全场汇总表：编号/排除/推方向/倾向/让球胜平负/比分/进球（4.34+4.57）
11. lint_handicap_only_channel — 只开让球：未开售胜平负时映射禁写单买主胜等（4.36）
12. lint_cold_upset_banner — 冷门预防统一亮牌：场场【冷门预防】触发=是|否（4.37）
13. lint_hc_spf_single — 文末【让球稳健推荐】无|≤3（4.38；研究板可免 4.52）
14. lint_deep_lock_receipt — 深让+锁*须【深让可锁】+初盘/水位（4.40）
15. lint_today_ticket — 文末【今日票面】空仓|方案+腿（4.41）；V17.4.76 同场串/让胜净胜；V17.4.77 大博精确比分 WARN
16. lint_delivery_pack — 交卷模式/初盘类型/认真拆≤3/伤停未知禁PROCEED（4.50）
17. lint_fake_heat_cold_exclude — 假热质疑禁止排冷侧无硬情报（4.52）
18. lint_thin_intel_score — 薄情报/伤停未知研究板装满三格须弱置信（4.52）
19. lint_quality_layer — 认真拆主菜质量层四槽；杯赛赛程须含轮换类词；全缺禁锁*满星（4.53）
20. lint_cup_unveiling_accuracy — 杯赛揭幕：不败须豁免行；薄情报强制比分弃权（4.56）
21. lint_must_gather_triple — 认真拆必采三件 WARN：伤停/机会代理/初盘（4.58）
21b. lint_fetch_channel — 认真拆须点名 analysisJs/接口优先/取证通道（4.78 WARN）
22. lint_score_pack — 锁*/深让可锁/屠杀档已装箱须含净胜≥3（4.77 WARN）
23. lint_hub_pairing — 低结构场最多进 1 张票；认真拆硬排须【强弱对位】打得到=否（4.80）
24. lint_edge_hub — 没边空仓须账本=过；押客腿≤1张票；排主胜须主场=挡得住（4.81）

用法：
    python3 lint_draft.py <草稿文件.md> [--day YYYY-MM-DD]   # 不传 --day：取路径中日期，无则今天
    python3 lint_draft.py /path/to/01-竞彩分析.md --day 2026-09-07
    python3 lint_draft.py --self-check

解析：标题含 vs/VS，或 周[一二三四五六日]001。0 场 → ERROR（禁止假绿）。

日闸常量：
    STRUCTURE_GATE_DAY = "2026-09-07"
    DIR_MUST_DAY = "2026-09-02"
    LEAN_DAY = "2026-09-04"
    EXCLUDE_DAY = "2026-09-14"
    EXCLUDE_INTEL_DAY = "2026-09-17"
    SEASONING_DAY = "2026-09-17"
    EURO_DEEP_AWAY_DAY = "2026-09-18"
    DUAL_DEBUT_DAY = "2026-09-18"
    SUMMARY_TABLE_DAY = "2026-09-18"
    SUMMARY_HC_COL_DAY = "2026-09-23"
    HC_ONLY_DAY = "2026-09-18"
    COLD_UPSET_DAY = "2026-09-20"
    HC_SPF_SINGLE_DAY = "2026-09-20"
    DEEP_LOCK_DAY = "2026-09-22"
    TICKET_DAY = "2026-09-22"
    TICKET16_DAY = "2026-10-13"
    TICKET_CROSS_DAY = "2026-10-15"
    TICKET_STABLE_DAY = "2026-10-19"
    HUB_PAIR_DAY = "2026-10-20"
    EDGE_HUB_DAY = "2026-10-20"
    MARKET_EDGE_DAY = "2026-10-21"
    PLAY_FREE_DAY = "2026-10-21"
    DOUBLE_DAY = "2026-10-21"
    STYLE_FETCH_DAY = "2026-10-21"
    LEDGER_SINGLE_DAY = "2026-10-21"
    SCORE_PACK_DAY = "2026-10-16"
    CANDIDATE_FIRST_DAY = "2026-10-13"
    PROCESS_FILE_DAY = "2026-10-15"
    LINEUP_GATE_DAY = "2026-09-22"
    DELIVERY_DAY = "2026-09-22"
    FLOW_FIX_DAY = "2026-09-22"
    JUDGE_FIX_DAY = "2026-09-22"
    QUALITY_LAYER_DAY = "2026-09-23"
    ACCURACY_DAY = "2026-09-23"
    MUST_GATHER_DAY = "2026-09-23"
    FETCH_CHANNEL_DAY = "2026-10-16"
    INTEL_DIR_DAY = "2026-10-12"
"""

import sys
import re
import argparse
from datetime import datetime

# === 日闸常量 ===
STRUCTURE_GATE_DAY = "2026-09-07"
DIR_MUST_DAY = "2026-09-02"
LEAN_DAY = "2026-09-04"
ICS_MIN_DAY = "2026-09-07"   # ICS≥70 或 CAUTION 从这天起检查
RED_FLAG_DAY = "2026-09-07"  # 红旗清单从这天起检查
EXCLUDE_DAY = "2026-09-14"   # 排除|剩余|二次固定行
EXCLUDE_INTEL_DAY = "2026-09-17"  # 排除三件套：硬情报/盘口质疑
SEASONING_DAY = "2026-09-17"  # 佐料整包：初盘为锚
EURO_DEEP_AWAY_DAY = "2026-09-18"  # 欧战深盘客闸 soft#8
DUAL_DEBUT_DAY = "2026-09-18"  # 双新军锁主闸 soft#9
SUMMARY_TABLE_DAY = "2026-09-18"  # 全场汇总表（排除/推方向/倾向/比分/进球）
SUMMARY_HC_COL_DAY = "2026-09-23"  # 汇总表必含让球胜平负列（4.57）
SUMMARY_FORCED_COL_DAY = "2026-10-08"  # 汇总表必含强制列 单选/a/b/c（4.68）
WATCH_PUSH_DAY = "2026-11-04"  # V17.4.99：没有一侧写观望，强制=不定，禁止硬装
HC_ONLY_DAY = "2026-09-18"  # 只开让球分通道（胜平负未开售）
COLD_UPSET_DAY = "2026-09-20"  # 冷门预防统一亮牌
HC_SPF_SINGLE_DAY = "2026-09-20"  # 让球稳健可荐文末块
DEEP_LOCK_DAY = "2026-09-22"  # 深让+锁*须【深让可锁】收据
TICKET_DAY = "2026-09-22"  # 【今日票面】主交卷（4.41）
TICKET16_DAY = "2026-10-13"  # V17.4.70：16元8+4+2+2；禁不败拧稳；禁胜+平复式
TICKET_CROSS_DAY = "2026-10-15"  # V17.4.76：过关禁同场两腿；稳让胜(主-N)须主推净胜≥N+1
TICKET_STABLE_DAY = "2026-10-19"  # V17.4.79：CAUTION禁稳；客热第二腿禁稳；让负进稳须净胜≥2
HUB_PAIR_DAY = "2026-10-20"  # V17.4.80：低结构场≤1张票；硬排须【强弱对位】打得到=否
EDGE_HUB_DAY = "2026-10-20"  # V17.4.81：没边空仓账本=过；押客禁胆；排主胜须主场=挡得住
MARKET_EDGE_DAY = "2026-10-21"  # V17.4.82/83：候选须【市场漏】行；没边只 WARN 记账
PLAY_FREE_DAY = "2026-10-21"  # V17.4.84：每张票≥2场（禁单关）；玩法不限（复式/大博比分不再拦）
DOUBLE_DAY = "2026-10-21"  # V17.4.85：每条命中路返还≥2倍本金（翻倍=过）；CAUTION场进票须复式
STABLE_NOLOSE_DAY = "2026-10-23"  # V17.4.95：稳票只须 回本=过（每条命中路≥本金）；博仍翻倍
STABLE_DOUBLE_DAY = "2026-10-27"  # V17.4.97：稳票回到 翻倍=过（回本窗口只覆盖 10-23～10-26）
STYLE_FETCH_DAY = "2026-10-21"  # V17.4.86：候选 01a 须【三页取证】（教练/裁判/捷报猫事实）
LEDGER_SINGLE_DAY = "2026-10-21"  # V17.4.87：账本单关放行（SP≥2.0｜我估≥40%｜≤4元，非稳）；免 CAUTION 复式
LEDGER_DUAL_DAY = "2026-10-22"  # V17.4.90：账本每天12元稳+博；候选/认真拆≤4
PLAY_MAP_DAY = "2026-10-22"  # V17.4.91：玩法不限落地；不败进稳禁倾向单选；票行只扫【今日票面】
RANGPING_STABLE_DAY = "2026-10-23"  # V17.4.94：让平禁进稳（只许博/大博）
INJURY_CORE_DAY = "2026-10-23"  # V17.4.92：伤停理由排胜负边须【伤停排除】核心缺=｜打不了=；否则暂缓
SCORE_PACK_DAY = "2026-10-16"  # V17.4.77：锁*/深让可锁/屠杀档比分篮须含净胜≥3
V18_DAY = "2026-11-12"  # V18：旧概率补丁、固定返还与强制比分规则退出新稿
PLAY_ROUTE_DAY = "2026-11-13"  # V18.1：候选须【玩法路由】+在售玩法SP；研究玩法与实际出票分层
CONSERVATIVE_DAY = "2026-11-13"  # V18.1：λ区间+区间依据必填；保守P 须与角点法脚本一致（禁手填）
MIRROR_DIRECTION_DAY = "2026-11-24"  # V17.4.100：镜像场（λ相对差<10%）禁主不败/客不败叙事档（4.99 量化落地）
MASSACRE_BRACKET_DAY = "2026-11-24"  # V17.4.100：让球≥1且让球侧=λ优势侧→比分篮须含该侧净胜≥3格（承4.26/4.77，升ERROR）
MODEL_ARGMAX_DAY = "2026-11-24"  # V17.4.100 shadow：方向档允许集不含p_model最高项→WARN（同类≥2才立硬闸）
MIRROR_LAMBDA_REL = 0.10  # 镜像场阈值：|λ_H-λ_A|/max(λ) < 10%
CANDIDATE_FIRST_DAY = "2026-10-13"  # V17.4.71：先【票面候选】再认真拆；票腿⊆候选
PROCESS_FILE_DAY = "2026-10-15"  # V17.4.72：候选须 01a 过程旁稿 + 过程= 链
LINEUP_GATE_DAY = "2026-09-22"  # 票面非空仓须【临场闸】（4.47）
DELIVERY_DAY = "2026-09-22"  # 交卷模式/初盘类型/认真拆≤3/伤停未知（4.50）
FLOW_FIX_DAY = "2026-09-22"  # 流程消矛盾：深让竞彩现盘/冷门仅认真拆（4.51）
JUDGE_FIX_DAY = "2026-09-22"  # 弱方向/假热闸/薄情报比分（4.52）
QUALITY_LAYER_DAY = "2026-09-23"  # 主菜质量层四槽（4.53）
ACCURACY_DAY = "2026-09-23"  # 准度/杯赛揭幕（4.56）
MUST_GATHER_DAY = "2026-09-23"  # 认真拆必采三件 WARN（4.58）
FETCH_CHANNEL_DAY = "2026-10-16"  # V17.4.78：认真拆须点名 analysisJs/接口优先（WARN）
INTEL_DIR_DAY = "2026-10-12"  # V17.4.69：排胜负边必须硬情报词（质疑不得单独过闸）
FORM_GATE_DAY = "2026-09-16" # 状态评分硬闸从这天起检查
BOTH_SCORE_DAY = "2026-09-16" # BOTH_SCORE 比分补偿从这天起检查
STATE_CRUSH_DAY = "2026-09-16" # 状态碾压冷门预警从这天起检查
MARKET_DIV_DAY = "2026-09-16"  # 跨市场背离预警从这天起检查


# 排除三件套：硬情报 / 盘口质疑 / 软词黑名单
EXCLUDE_HARD_RE = re.compile(
    r'伤停|轮换|状态|战意|连败|克制|板凳|阵容|留力|分心|高原|深度|保级|争冠|残阵|停赛|主力缺|零封|火力'
)
EXCLUDE_MARKET_RE = re.compile(r'背离|撤热|异动|假热|亚盘|水位|降赔|升赔|初盘|终盘')
EXCLUDE_SOFT_ONLY_RE = re.compile(
    r'主场优势|主场有优势|经验|名气|抵消|纸面实力|纸面强|传统强队'
)


# === 导入 structure_gate ===
import importlib.util
import os

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("structure_gate", os.path.join(_SCRIPT_DIR, "structure_gate.py"))
structure_gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(structure_gate)

compute_structure_tag = structure_gate.compute_structure_tag
get_enforced_direction = structure_gate.get_enforced_direction
parse_sp_line = structure_gate.parse_sp_line

_exec_spec = importlib.util.spec_from_file_location('lint_execution', os.path.join(_SCRIPT_DIR, 'lint_execution.py'))
_exec_module = importlib.util.module_from_spec(_exec_spec)
_exec_spec.loader.exec_module(_exec_module)
lint_execution = _exec_module.lint_execution

_cons_spec = importlib.util.spec_from_file_location(
    'conservative_probability', os.path.join(_SCRIPT_DIR, 'conservative_probability.py'))
_cons_module = importlib.util.module_from_spec(_cons_spec)
_cons_spec.loader.exec_module(_cons_module)
conservative_model = _cons_module.conservative_model
result_probabilities = _cons_module.result_probabilities
score_matrix = _cons_module.score_matrix


MATCH_CODE_RE = re.compile(r'周[一二三四五六日]\d{3}')
VS_SPLIT_RE = re.compile(r'(?i)\bvs\b')
_SKIP_HEADERS = ('复盘', '附录', '总体', '模板', '今晚研究', '钉槽', '目录', '精选场次')


def is_match_header(header: str) -> bool:
    """比赛段：vs/VS，或周一～周日+三位编号。"""
    h = header.strip()
    if any(k in h for k in _SKIP_HEADERS):
        return False
    return 'vs' in h.lower() or bool(MATCH_CODE_RE.search(h))


def parse_sections(filepath: str) -> list[dict]:
    """解析 markdown 草稿文件，返回比赛段列表。"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    sections = []
    parts = re.split(r'\n## ', content)
    for part in parts:
        lines = part.strip().split('\n')
        if not lines:
            continue
        header = lines[0].strip().lstrip('#').strip()
        if not is_match_header(header):
            continue
        sections.append({
            'header': header,
            'lines': lines,
            'raw': part,
        })
    return sections


def lint_low_structure_weld(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    低结构焊死倾向检测。
    draw_priority 场若写了「主胜」「客胜」「锁平」→ warn。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < STRUCTURE_GATE_DAY:
        return []

    warnings = []
    for sec in sections:
        lines = sec['lines']
        header = sec['header']

        # 提取 SP
        sp = None
        for line in lines:
            sp = parse_sp_line(line)
            if sp:
                break
        if not sp:
            continue

        tag = compute_structure_tag(sp[0], sp[1], sp[2])
        if tag != "draw_priority":
            continue

        # 检查是否焊死倾向
        for line in lines:
            if '方向｜倾向｜比分' in line or '方向｜' in line:
                # draw_priority 场禁止倾向主胜/客胜/锁平
                if re.search(r'倾向\s*主胜|倾向\s*客胜|锁\s*平|锁主|锁客', line):
                    warnings.append({
                        'rule': 'lint_low_structure_weld',
                        'severity': 'WARN',
                        'match': header,
                        'sp': sp,
                        'line': line.strip(),
                        'message': f"draw_priority 场焊死倾向: {line.strip()[:80]}"
                    })
                break
    return warnings


def lint_02_atom_text(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    检查 02 对外句面是否含「防平」硬焊措辞。
    仅检测真正的硬焊：把防平与锁单写在一起，如「主胜（防平）」「锁主防平」。
    正常的「倾向主胜｜1-1 防」不算硬焊。
    """
    if day and day < STRUCTURE_GATE_DAY:
        return []

    warnings = []
    # 硬焊措辞：锁单与防平混写、或把防平当方向的一部分
    hard_weld_patterns = [
        r'主胜\s*[(（].*防平',      # 主胜（防平）
        r'客胜\s*[(（].*防平',      # 客胜（防平）
        r'锁[主客平].*防平',         # 锁主防平、锁客防平
        r'防平.*锁[主客平]',         # 防平锁主
        r'主胜防平|客胜防平|锁平防主|锁平防客',  # 无括号直接连写
    ]

    for sec in sections:
        lines = sec['lines']
        header = sec['header']

        for line in lines:
            # 跳过 01 内部格式行（方向= / 单子倾向= / 方向三步），只检查 02 对外句面
            if '方向=' in line or '单子倾向=' in line or '【方向三步】' in line:
                continue
            for pat in hard_weld_patterns:
                if re.search(pat, line):
                    warnings.append({
                        'rule': 'lint_02_atom_text',
                        'severity': 'WARN',
                        'match': header,
                        'line': line.strip(),
                        'message': f"02 句面硬焊措辞: {line.strip()[:80]}"
                    })
                    break
    return warnings


def _delivery_mode(filepath: str | None) -> str | None:
    """Return 研究板|下注单 from file head, or None."""
    if not filepath:
        return None
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            head = f.read().split('\n## ', 1)[0]
    except OSError:
        return None
    m = re.search(r'交卷模式\s*=\s*(研究板|下注单)', head)
    return m.group(1) if m else None


def lint_02_must_direction(
    sections: list[dict], day: str | None = None, filepath: str | None = None
) -> list[dict]:
    """
    4.22.3 方向必须给。检查每场是否有方向原子。
    V17.4.52：研究板允许 观望/不定罩；下注单仍须锁*/不败。
    V17.4.99：下注单没有一侧可写观望（须倾向=不定且有弃因）；禁止硬装成不败。
    """
    if day and day < DIR_MUST_DAY:
        return []

    warnings = []
    valid_atoms = ['锁主', '锁客', '锁平', '主不败', '客不败', '主胜', '客胜', '平局']
    soft_atoms = ['观望', '不定罩']
    mode = _delivery_mode(filepath)
    allow_soft = (not day or day >= JUDGE_FIX_DAY) and mode == '研究板'

    for sec in sections:
        lines = sec['lines']
        header = sec['header']
        blob = '\n'.join(lines)

        has_direction = False
        has_soft = False
        for line in lines:
            if '方向｜倾向｜比分' in line or '方向｜' in line or '方向=' in line:
                for atom in valid_atoms:
                    if atom in line:
                        has_direction = True
                        break
                if not has_direction:
                    for atom in soft_atoms:
                        if atom in line:
                            has_soft = True
                            break
                break

        if has_direction:
            if day and day >= WATCH_PUSH_DAY and re.search(
                r'方向\s*=\s*(?:主不败|客不败|锁主|锁客|锁平)', blob
            ) and re.search(r'倾向\s*=\s*不定', blob) and not re.search(
                r'倾向\s*=\s*(?:主胜|客胜|平)(?:[^\u4e00-\u9fff]|$)', blob
            ):
                warnings.append({
                    'rule': 'lint_02_must_direction',
                    'severity': 'ERROR',
                    'match': header,
                    'message': '没有一侧禁止硬装成不败或锁，方向改观望（V17.4.99）',
                })
            continue
        if has_soft and allow_soft:
            continue
        if has_soft and mode == '下注单':
            if day and day >= WATCH_PUSH_DAY and '观望' in blob:
                if not re.search(r'倾向\s*=\s*不定', blob):
                    warnings.append({
                        'rule': 'lint_02_must_direction',
                        'severity': 'ERROR',
                        'match': header,
                        'message': '观望场倾向必须=不定（V17.4.99）',
                    })
                elif not re.search(r'(?:弃因|理由)\s*=\s*\S', blob):
                    warnings.append({
                        'rule': 'lint_02_must_direction',
                        'severity': 'ERROR',
                        'match': header,
                        'message': '观望须一句弃因（理由=或弃因=；V17.4.99）',
                    })
                continue
            warnings.append({
                'rule': 'lint_02_must_direction',
                'severity': 'ERROR',
                'match': header,
                'message': '下注单禁止方向=观望/不定罩（须锁*|不败；V17.4.52）',
            })
            continue
        if has_soft and not allow_soft:
            if re.search(r'弱置信\s*=\s*是|情报档\s*=\s*(偏薄|不足)', blob):
                continue
            warnings.append({
                'rule': 'lint_02_must_direction',
                'severity': 'ERROR',
                'match': header,
                'message': '方向=观望须交卷模式=研究板，或同场弱置信/情报档偏薄 (V17.4.52)',
            })
            continue
        warnings.append({
            'rule': 'lint_02_must_direction',
            'severity': 'ERROR',
            'match': header,
            'message': "方向原子缺失（禁止空槽/胶着）"
        })
    return warnings


def lint_lean_pack(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    4.22.4 倾向必须 ∈ 允许集。
    单子倾向只能是：主胜 / 客胜 / 平 / 不定。
    """
    if day and day < LEAN_DAY:
        return []

    # 方向 → 允许倾向集合（含不定）
    allowed_leans = {
        '锁主':  {'主胜', '不定'},
        '锁客':  {'客胜', '不定'},
        '锁平':  {'平', '不定'},
        '主不败': {'主胜', '平', '不定'},
        '客不败': {'客胜', '平', '不定'},
        '主胜':  {'主胜', '不定'},
        '客胜':  {'客胜', '不定'},
        '平局':  {'平', '不定'},
        '观望': {'不定'},
        '不定罩': {'不定'},
    }

    valid_lean_tokens = {'主胜', '客胜', '平', '不定'}

    warnings = []
    for sec in sections:
        lines = sec['lines']
        header = sec['header']

        direction = None
        lean = None
        for line in lines:
            if '方向｜倾向｜比分' in line or '方向｜' in line or '方向=' in line:
                if '主不败' in line:
                    direction = '主不败'
                elif '客不败' in line:
                    direction = '客不败'
                elif '锁主' in line:
                    direction = '锁主'
                elif '锁客' in line:
                    direction = '锁客'
                elif '锁平' in line:
                    direction = '锁平'
                elif '观望' in line:
                    direction = '观望'
                elif '不定罩' in line:
                    direction = '不定罩'
                elif '主胜' in line and '倾向' not in line and '单子倾向' not in line:
                    direction = '主胜'
                elif '客胜' in line and '倾向' not in line and '单子倾向' not in line:
                    direction = '客胜'
                elif '平局' in line:
                    direction = '平局'

                # 提取倾向（优先 02 格式，回退 01 格式；V17.4.57 认 倾向=）
                # 02/4.57: 倾向=主胜｜… 或 倾向 主胜｜…
                m = re.search(r'(?<!单子)倾向\s*=\s*([^｜\|]+)', line)
                if not m:
                    m = re.search(r'(?<!单子)倾向\s+([^｜\|=]+)', line)
                if not m:
                    # 01 格式: 单子倾向=主胜｜...
                    m = re.search(r'单子倾向\s*=\s*([^｜\|]+)', line)
                if m:
                    lean = m.group(1).strip()
                    # 去掉括号注释如 "主胜（防平）"
                    lean = re.split(r'[（(]', lean)[0].strip()
                break

        if not direction:
            continue
        if not lean:
            # 方向给了但倾向缺失：锁* 场可省略（等同所锁），但主不败/客不败必须写倾向或不定
            if direction in ('主不败', '客不败'):
                warnings.append({
                    'rule': 'lint_lean_pack',
                    'severity': 'WARN',
                    'match': header,
                    'message': f"{direction} 场倾向缺失（应写 主胜/客胜/平/不定）"
                })
            continue

        # 倾向必须是合法 token
        if lean not in valid_lean_tokens:
            warnings.append({
                'rule': 'lint_lean_pack',
                'severity': 'ERROR',
                'match': header,
                'message': f"倾向非法 '{lean}'（只能是 主胜/客胜/平/不定）"
            })
            continue

        # 倾向必须在方向允许集内
        allowed = allowed_leans.get(direction, set())
        if lean not in allowed:
            warnings.append({
                'rule': 'lint_lean_pack',
                'severity': 'ERROR',
                'match': header,
                'message': f"{direction} 场倾向 '{lean}' 超出允许集（允许: {allowed}）"
            })

    return warnings


def _parse_remaining_set(rem_raw: str) -> set[str]:
    """Parse 剩余={主胜,平} or {主,平}/{客,平}/{主,客} or {主胜,平,客胜}（暂缓）."""
    s = rem_raw.replace('，', ',').strip()
    # 三向须优先于「主胜,平」子串匹配（V17.4.47 暂缓）
    if ('主胜' in s and '客胜' in s and '平' in s) or re.search(
        r'主\s*,\s*平\s*,\s*客|主\s*,\s*客\s*,\s*平|平\s*,\s*主\s*,\s*客', s
    ):
        return {'主胜', '平', '客胜'}
    if re.search(r'主胜\s*,\s*平|平\s*,\s*主胜', s) or re.search(r'^\s*主\s*,\s*平\s*$', s) or re.search(r'^\s*平\s*,\s*主\s*$', s):
        return {'主胜', '平'}
    if re.search(r'客胜\s*,\s*平|平\s*,\s*客胜', s) or re.search(r'^\s*客\s*,\s*平\s*$', s) or re.search(r'^\s*平\s*,\s*客\s*$', s):
        return {'客胜', '平'}
    if re.search(r'主胜\s*,\s*客胜|客胜\s*,\s*主胜', s) or re.search(r'^\s*主\s*,\s*客\s*$', s) or re.search(r'^\s*客\s*,\s*主\s*$', s):
        return {'主胜', '客胜'}
    tokens = set()
    for tok in ('主胜', '客胜', '平'):
        if tok in s:
            tokens.add(tok)
    return tokens


def lint_exclude_three_step(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.27：01 每场须有 排除=｜剩余=｜二次=（二次须含 倾斜…→ 或 分不清→ 分叉）。
    V17.4.47：排除=暂缓 合法（剩余期望三向）；剩{主胜,客胜} 禁止二次写主不败/客不败。
    V17.4.52：二次可 →观望|不定罩（研究板弱方向）。
    """
    if day and day < EXCLUDE_DAY:
        return []

    warnings = []
    valid_exclude = {'主胜', '平', '客胜'}
    valid_secondary = {'锁主', '锁平', '锁客', '主不败', '客不败', '观望', '不定罩'}

    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])

        if '方向=' not in blob and '【方向三步】' not in blob and '排除=' not in blob:
            continue

        m_ex = re.search(r'排除\s*=\s*(主胜|平|客胜|暂缓)', blob)
        m_rem = re.search(r'剩余\s*=\s*\{([^}]+)\}', blob)
        # 二次=… → 锁主|…  （允许中间夹 倾斜/分不清/深让降维；4.52 观望）
        m_sec = re.search(
            r'二次\s*=\s*([^\n]*?)(→|->)\s*(锁主|锁平|锁客|主不败|客不败|观望|不定罩)',
            blob,
        )
        # 兼容旧稿：二次=锁主（无箭头）
        m_sec_legacy = re.search(
            r'二次\s*=\s*(锁主|锁平|锁客|主不败|客不败|观望|不定罩)\b', blob
        )

        if not m_ex:
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'ERROR',
                'match': header,
                'message': '缺少 排除=<主胜|平|客胜|暂缓>（V17.4.27/4.47 固定行）',
            })
            continue

        exclude = m_ex.group(1)
        rem_tokens: set[str] = set()
        if not m_rem:
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'ERROR',
                'match': header,
                'message': '缺少 剩余={…}（V17.4.27 固定行）',
            })
        else:
            rem_tokens = _parse_remaining_set(m_rem.group(1))

        if m_sec:
            secondary = m_sec.group(3)
            fork = m_sec.group(1) or ''
            if ('倾斜' not in fork) and ('分不清' not in fork) and ('深让' not in fork):
                warnings.append({
                    'rule': 'lint_exclude_three_step',
                    'severity': 'WARN',
                    'match': header,
                    'message': '二次= 箭头前须含「倾斜…」或「分不清」（或深让降维说明）',
                })
        elif m_sec_legacy:
            secondary = m_sec_legacy.group(1)
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'WARN',
                'match': header,
                'message': '二次= 缺分叉（应为 倾斜…→锁* 或 分不清→不败｜单子腿=）',
            })
        else:
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'ERROR',
                'match': header,
                'message': '缺少 二次=倾斜…→锁* 或 分不清→不败（V17.4.27）',
            })
            continue

        if secondary not in valid_secondary:
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'ERROR',
                'match': header,
                'message': f"二次非法 '{secondary}'",
            })
            continue

        if exclude == '暂缓':
            if rem_tokens and rem_tokens != {'主胜', '平', '客胜'}:
                warnings.append({
                    'rule': 'lint_exclude_three_step',
                    'severity': 'WARN',
                    'match': header,
                    'message': f"排除=暂缓 时剩余期望 {{主胜,平,客胜}}，实为 {rem_tokens}（V17.4.47）",
                })
        elif rem_tokens and len(rem_tokens) == 2:
            expected = valid_exclude - {exclude}
            if rem_tokens != expected:
                warnings.append({
                    'rule': 'lint_exclude_three_step',
                    'severity': 'WARN',
                    'match': header,
                    'message': f"剩余 {rem_tokens} 与排除={exclude} 不一致（期望 {expected}）",
                })

        if rem_tokens == {'主胜', '客胜'} and secondary in ('主不败', '客不败'):
            warnings.append({
                'rule': 'lint_exclude_three_step',
                'severity': 'ERROR',
                'match': header,
                'message': '剩余={主胜,客胜} 禁止二次写主不败/客不败（须锁主|锁客）',
            })

        if exclude != '暂缓':
            if secondary == '主不败' and rem_tokens and rem_tokens != {'主胜', '平'}:
                warnings.append({
                    'rule': 'lint_exclude_three_step',
                    'severity': 'WARN',
                    'match': header,
                    'message': f"二次→主不败 但剩余={rem_tokens}（期望 {{主胜,平}}）",
                })
            if secondary == '客不败' and rem_tokens and rem_tokens != {'客胜', '平'}:
                warnings.append({
                    'rule': 'lint_exclude_three_step',
                    'severity': 'WARN',
                    'match': header,
                    'message': f"二次→客不败 但剩余={rem_tokens}（期望 {{客胜,平}}）",
                })

    return warnings


def lint_exclude_intel_gate(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.31 排除三件套：排除=主胜/客胜 时，理由须含硬情报词，或质疑=含盘口词。
    禁止仅软词（主场优势/经验/名气/抵消…）排胜负边。排除=平 不强制硬词。
    V17.4.47：排除=暂缓 跳过硬词闸（理由须非空：ICS低|揭幕|槽不足）。
    V17.4.69（≥INTEL_DIR_DAY）：排胜负边必须硬情报词；质疑/盘口不得单独过闸。
    """
    if day and day < EXCLUDE_INTEL_DAY:
        return []

    hard_only = (not day) or day >= INTEL_DIR_DAY
    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if '排除=' not in blob and '排除 =' not in blob:
            continue

        m = re.search(
            r'排除\s*=\s*(主胜|平|客胜|暂缓)\s*｜\s*理由\s*=\s*([^｜\n]+)(?:\s*｜\s*质疑\s*=\s*([^｜\n]+))?',
            blob,
        )
        if not m:
            # 兼容无「质疑=」旧行：排除=X｜理由=Y
            m = re.search(r'排除\s*=\s*(主胜|平|客胜|暂缓)\s*｜\s*理由\s*=\s*([^｜\n]+)', blob)
        if not m:
            continue

        exclude = m.group(1)
        reason = m.group(2).strip()
        challenge = (m.group(3).strip() if m.lastindex >= 3 and m.group(3) else '')

        if exclude == '暂缓':
            if not reason or reason in ('·', '…', '-', '无'):
                warnings.append({
                    'rule': 'lint_exclude_intel_gate',
                    'severity': 'ERROR',
                    'match': header,
                    'message': '排除=暂缓 仍须写非空理由（情报档偏薄|不足|揭幕|槽不足；V17.4.52）',
                })
            continue

        if exclude == '平':
            if not reason or reason in ('·', '…', '-'):
                warnings.append({
                    'rule': 'lint_exclude_intel_gate',
                    'severity': 'ERROR',
                    'match': header,
                    'message': '排除=平 仍须写非空理由（V17.4.31）',
                })
            continue

        # 排主胜/客胜
        has_hard = bool(EXCLUDE_HARD_RE.search(reason))
        has_market = bool(EXCLUDE_MARKET_RE.search(reason) or EXCLUDE_MARKET_RE.search(challenge))
        # 质疑=无 不算市场质疑
        if challenge in ('无', '·', '…', '-', ''):
            challenge_ok = False
        else:
            challenge_ok = bool(EXCLUDE_MARKET_RE.search(challenge)) or has_market

        soft_hit = bool(EXCLUDE_SOFT_ONLY_RE.search(reason))
        if soft_hit and not has_hard:
            if hard_only or not challenge_ok:
                warnings.append({
                    'rule': 'lint_exclude_intel_gate',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        f'排除={exclude} 理由「{reason}」像软词排胜负边；'
                        f'须硬情报（伤停/轮换/状态/战意/连败/克制/板凳…）'
                        + (' (V17.4.69 情报定方向)' if hard_only else '或质疑=盘口词 (V17.4.31)')
                    ),
                })
                continue

        if hard_only and not has_hard:
            warnings.append({
                'rule': 'lint_exclude_intel_gate',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'排除={exclude} 缺硬情报词；质疑/盘口不得单独定排除，'
                    f'SP 不得定方向 (V17.4.69 情报定方向)'
                ),
            })
            continue

        if not hard_only and not has_hard and not challenge_ok:
            warnings.append({
                'rule': 'lint_exclude_intel_gate',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'排除={exclude} 缺硬情报词且无盘口质疑；'
                    f'SP 不得单独决定排除 (V17.4.31 三件套)'
                ),
            })

    return warnings


def lint_fake_heat_cold_exclude(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.52：质疑含假热时，禁止仅凭假热排除冷侧（须另有硬情报词）。
    主热假热 → 冷侧=客胜；客热假热 → 冷侧=主胜；仅「假热」→ 排胜负边都须硬词。
    """
    if day and day < JUDGE_FIX_DAY:
        return []

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        m = re.search(
            r'排除\s*=\s*(主胜|平|客胜|暂缓)\s*｜\s*理由\s*=\s*([^｜\n]+)(?:\s*｜\s*质疑\s*=\s*([^｜\n]+))?',
            blob,
        )
        if not m:
            continue
        exclude = m.group(1)
        reason = m.group(2).strip()
        challenge = (m.group(3).strip() if m.lastindex >= 3 and m.group(3) else '')
        if exclude not in ('主胜', '客胜'):
            continue
        if '假热' not in challenge:
            continue
        has_hard = bool(EXCLUDE_HARD_RE.search(reason))
        # 热侧：主热/主假热 → 热=主；客热/客假热 → 热=客
        home_hot = bool(re.search(r'主(?:队)?(?:热|假热)|主胜假热|主热假热', challenge))
        away_hot = bool(re.search(r'客(?:队)?(?:热|假热)|客胜假热|客热假热', challenge))
        if home_hot and not away_hot:
            cold = '客胜'
        elif away_hot and not home_hot:
            cold = '主胜'
        else:
            # 未标主/客热：假热不得单独排任一侧
            cold = exclude
        if exclude == cold and not has_hard:
            warnings.append({
                'rule': 'lint_fake_heat_cold_exclude',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'质疑含假热却排除={exclude}（冷侧/未标热侧）且理由无硬情报；'
                    f'假热只削弱热侧锁*，不得单独排冷侧 (V17.4.52)'
                ),
            })
    return warnings


def lint_thin_intel_score(
    sections: list[dict], day: str | None = None, filepath: str | None = None
) -> list[dict]:
    """
    V17.4.52：研究板 +（伤停未知|情报档偏薄/不足）时，
    若装箱三格（主/次/防或 x-y / a-b / c-d）须写弱置信=是；否则应比分弃权。
    """
    if day and day < JUDGE_FIX_DAY:
        return []
    mode = _delivery_mode(filepath)
    if mode == '下注单':
        return []  # 下注单另有默认弃权纪律；本闸盯研究板假满格

    warnings = []
    injury_unknown = re.compile(
        r'伤停[^\n]{0,40}(未知|未见|无可靠源|槽弱)|伤停\s*[=：:]\s*(未知|未见|无可靠源|槽弱)'
    )
    thin = re.compile(r'情报档\s*=\s*(偏薄|不足)')
    weak = re.compile(r'弱置信\s*=\s*是')
    abandon = re.compile(r'比分弃权')
    packed = re.compile(
        r'主\s*/\s*次\s*/\s*防\s*=\s*\d|主/次/防\s*=\s*\d|'
        r'\d\s*[-:]\s*\d\s*/\s*\d\s*[-:]\s*\d\s*/\s*\d\s*[-:]\s*\d'
    )

    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not (injury_unknown.search(blob) or thin.search(blob)):
            continue
        if abandon.search(blob):
            continue
        if not packed.search(blob):
            continue
        if weak.search(blob):
            continue
        warnings.append({
            'rule': 'lint_thin_intel_score',
            'severity': 'ERROR',
            'match': header,
            'message': (
                '伤停未知/情报档偏薄时研究板默认比分弃权；'
                '若装箱三格须写 弱置信=是 (V17.4.52)'
            ),
        })
    return warnings


def lint_seasoning_pack(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.32 佐料整包：【出票】可介入/试探 时，须同屏有初盘锚 + 水位标记。
    V17.4.50：初盘须标类型；竞彩现盘可用「水位=竞彩现盘对照」，禁装真开盘路径。
    观望场不强制（仍鼓励写）。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < SEASONING_DAY:
        return []

    warnings = []
    ticket_intervene = re.compile(r'【出票】[^\n]*(可介入|可试探|试探)')
    has_open = re.compile(r'初盘\s*=')
    typed_open = re.compile(r'初盘\s*=\s*(真开盘|竞彩现盘|缺)')
    has_water = re.compile(r'水位路径\s*=|水位\s*=')
    fake_path_on_jc = re.compile(
        r'初盘\s*=\s*竞彩现盘[^\n]*(水位路径\s*=\s*(稳定|撤热|灌热|背离)|水位\s*=\s*(稳定|撤热|灌热|背离))'
    )
    missing_type_open = re.compile(r'初盘(?:锚)?\s*=(?!\s*(真开盘|竞彩现盘|缺))')

    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not ticket_intervene.search(blob):
            continue
        if '不荐' in blob and re.search(r'【出票】[^\n]*不荐', blob):
            if re.search(r'【出票】\s*不荐', blob) and not re.search(r'【出票】[^\n]*可介入', blob):
                continue
        missing = []
        if not has_open.search(blob):
            missing.append('初盘=')
        elif day and day >= DELIVERY_DAY and not typed_open.search(blob):
            # 有初盘=但未标类型
            if missing_type_open.search(blob) or re.search(r'初盘锚\s*=', blob):
                warnings.append({
                    'rule': 'lint_seasoning_pack',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '出票可介入须写 初盘=真开盘|竞彩现盘|缺（禁初盘锚=无类型；V17.4.50）'
                    ),
                })
        if re.search(r'初盘\s*=\s*缺', blob):
            warnings.append({
                'rule': 'lint_seasoning_pack',
                'severity': 'ERROR',
                'match': header,
                'message': '初盘=缺 禁止出票可介入 (V17.4.50)',
            })
            continue
        if not has_water.search(blob):
            missing.append('水位路径=|水位=')
        if missing:
            warnings.append({
                'rule': 'lint_seasoning_pack',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'出票可介入但缺佐料整包标记 {",".join(missing)}；'
                    f'初盘为锚、水位看路径/对照，禁只报即时SP (V17.4.32/4.50)'
                ),
            })
        if day and day >= DELIVERY_DAY and fake_path_on_jc.search(blob):
            warnings.append({
                'rule': 'lint_seasoning_pack',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '初盘=竞彩现盘 禁止写撤热/灌热/背离开盘路径；'
                    '须水位=竞彩现盘对照 (V17.4.50)'
                ),
            })

    return warnings


def lint_delivery_pack(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """
    V17.4.50：文首交卷模式；扫盘初盘类型；认真拆（含取证清单）≤3；伤停未知禁 PROCEED。
    """
    if day and day < DELIVERY_DAY:
        return []
    if not filepath:
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return [{
            'rule': 'lint_delivery_pack',
            'severity': 'ERROR',
            'match': filepath,
            'message': '无法读取文件做交卷二分检查',
        }]

    warnings = []
    # 文首（首个 ## 之前）须点名交卷模式
    head = content.split('\n## ', 1)[0]
    if not re.search(r'交卷模式\s*=\s*(研究板|下注单)', head):
        warnings.append({
            'rule': 'lint_delivery_pack',
            'severity': 'ERROR',
            'match': '文首',
            'message': '文首须写 交卷模式=研究板|下注单 (V17.4.50)',
        })

    # 认真拆：含「### 取证清单」或「【取证清单】」的比赛段
    deep_headers = []
    for sec in sections:
        blob = '\n'.join(sec['lines'])
        if re.search(r'###?\s*取证清单|【取证清单】', blob):
            deep_headers.append(sec['header'])
    deep_cap = 4 if (day and day >= LEDGER_DUAL_DAY) else 3
    if len(deep_headers) > deep_cap:
        warnings.append({
            'rule': 'lint_delivery_pack',
            'severity': 'ERROR',
            'match': '全文',
            'message': (
                f'重点认真拆 {len(deep_headers)} 场（含取证清单）>{deep_cap}；'
                f'须砍到≤{deep_cap} 或亲爱的点名破例 '
                f'({"V17.4.90 稳+博可≤4" if deep_cap == 4 else "V17.4.50"}):'
                + '；'.join(h[:24] for h in deep_headers[:6])
            ),
        })

    injury_unknown = re.compile(
        r'伤停[^\n]{0,40}(未知|未见|无可靠源|槽弱)|伤停\s*[=：:]\s*(未知|未见|无可靠源|槽弱)'
    )
    proceed_re = re.compile(r'(?:动作\s*[=：:]\s*)?PROCEED|ICS[^\n]{0,30}PROCEED')
    typed_open = re.compile(r'初盘\s*=\s*(真开盘|竞彩现盘|缺)')
    any_open = re.compile(r'初盘(?:锚)?\s*=')
    path_words = re.compile(r'水位路径\s*=\s*(稳定|撤热|灌热|背离)|水位\s*=\s*(稳定|撤热|灌热|背离)')

    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if injury_unknown.search(blob) and proceed_re.search(blob):
            warnings.append({
                'rule': 'lint_delivery_pack',
                'severity': 'ERROR',
                'match': header,
                'message': '伤停未知/未见/槽弱 禁止 PROCEED 装齐全；最高 CAUTION (V17.4.50)',
            })
        # 有扫盘/出票痕迹时须标初盘类型（有初盘=或现SP+让球同屏）
        has_scan = bool(
            any_open.search(blob)
            or re.search(r'现\s*SP\s*=|JC_SP\s*=|让球现\s*=', blob)
        )
        if has_scan and any_open.search(blob) and not typed_open.search(blob):
            warnings.append({
                'rule': 'lint_delivery_pack',
                'severity': 'ERROR',
                'match': header,
                'message': '扫盘须写 初盘=真开盘|竞彩现盘|缺（禁无类型的初盘锚=；V17.4.50）',
            })
        if re.search(r'初盘\s*=\s*竞彩现盘', blob) and path_words.search(blob):
            # 允许同屏有真开盘叙事时例外：若同时写了真开盘则不拦
            if not re.search(r'初盘\s*=\s*真开盘', blob):
                warnings.append({
                    'rule': 'lint_delivery_pack',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '初盘=竞彩现盘 禁止撤热/灌热/背离路径词；'
                        '写水位=竞彩现盘对照 (V17.4.50)'
                    ),
                })

    return warnings


def lint_quality_layer(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.53：认真拆须【主菜质量层】四槽；杯赛赛程须含轮换类词；
    四槽值皆为光秃缺且锁*+满星(≥4) → ERROR。
    """
    if day and day < QUALITY_LAYER_DAY:
        return []

    cup_re = re.compile(
        r'杯|锦标赛|英锦|联赛杯|足总杯|社区盾|超级杯|欧冠|欧联|欧协|揭幕'
    )
    slot_keys = ('机会质量', '风格对位', '赛程·轮换', '比赛状态')
    # also accept 赛程轮换 without middle dot
    slot_alt = {
        '赛程·轮换': re.compile(r'赛程[·･・]?轮换\s*[=：:]'),
        '机会质量': re.compile(r'机会质量\s*[=：:]'),
        '风格对位': re.compile(r'风格对位\s*[=：:]'),
        '比赛状态': re.compile(r'比赛状态\s*[=：:]'),
    }
    bare_que = None  # unused; bare缺 judged via slot value
    rot_ok = re.compile(r'轮换|揭幕|双赛|负荷')
    star4 = re.compile(r'★{4}')
    lock_star = re.compile(r'方向\s*[=：:]\s*锁(主|客|平)|锁主|锁客|锁平')

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not re.search(r'###?\s*取证清单|【取证清单】', blob):
            continue
        if '【主菜质量层】' not in blob:
            warnings.append({
                'rule': 'lint_quality_layer',
                'severity': 'ERROR',
                'match': header,
                'message': '认真拆须写【主菜质量层】四槽（可缺禁编；V17.4.53）',
            })
            continue
        missing = [k for k, rx in slot_alt.items() if not rx.search(blob)]
        if missing:
            warnings.append({
                'rule': 'lint_quality_layer',
                'severity': 'ERROR',
                'match': header,
                'message': f'主菜质量层缺槽：{",".join(missing)} (V17.4.53)',
            })
        is_cup = bool(cup_re.search(header) or cup_re.search(blob))
        if is_cup:
            m = re.search(r'赛程[·･・]?轮换\s*[=：:]\s*([^\n]+)', blob)
            val = (m.group(1) if m else '').strip()
            # 光秃「缺」不合格；「缺｜杯赛轮换未核」因含轮换词合格
            if not val or not rot_ok.search(val):
                warnings.append({
                    'rule': 'lint_quality_layer',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '杯赛/揭幕 赛程·轮换 须含轮换|揭幕|双赛|负荷 '
                        '（未知写 缺｜杯赛轮换未核；V17.4.53）'
                    ),
                })
        # all four bare 缺 + lock* + ≥4 stars
        def _slot_bare_que(key_pat: str) -> bool:
            m = re.search(key_pat + r'\s*[=：:]\s*([^\n|｜]+)', blob)
            if not m:
                return False
            return m.group(1).strip() == '缺'

        all_que = all([
            _slot_bare_que(r'机会质量'),
            _slot_bare_que(r'风格对位'),
            _slot_bare_que(r'赛程[·･・]?轮换'),
            _slot_bare_que(r'比赛状态'),
        ])
        if all_que and lock_star.search(blob) and star4.search(blob):
            warnings.append({
                'rule': 'lint_quality_layer',
                'severity': 'ERROR',
                'match': header,
                'message': '质量层四槽全缺禁止锁*且研究星≥★★★★；降不败/降星或补源 (V17.4.53)',
            })
    return warnings


def lint_cup_unveiling_accuracy(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.56：杯赛揭幕准度闸。
    - 揭幕场写主不败/客不败须有【杯赛揭幕闸】+豁免=非空（禁纯联赛外推）
    - 揭幕+（伤停未知|偏薄/不足）装箱三格 → 强制比分弃权（弱置信不可绕过）
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < ACCURACY_DAY:
        return []

    cupish = re.compile(r'杯|锦标赛|英锦|联赛杯|足总杯|社区盾|超级杯|欧冠|欧联|欧协')
    unveil = re.compile(r'揭幕|首秀|英锦|锦标赛')
    undefeated = re.compile(r'主不败|客不败')
    gate = re.compile(r'【杯赛揭幕闸】')
    injury_unknown = re.compile(
        r'伤停[^\n]{0,40}(未知|未见|无可靠源|槽弱)|伤停\s*[=：:]\s*(未知|未见|无可靠源|槽弱)'
    )
    thin = re.compile(r'情报档\s*=\s*(偏薄|不足)')
    abandon = re.compile(r'比分弃权')
    packed = re.compile(
        r'主\s*/\s*次\s*/\s*防\s*=\s*\d|主/次/防\s*=\s*\d|'
        r'\d\s*[-:]\s*\d\s*/\s*\d\s*[-:]\s*\d\s*/\s*\d\s*[-:]\s*\d'
    )
    exempt_ok = re.compile(
        r'豁免\s*=\s*(捷报|雷速|名单|伤停有源|非联赛|硬情报|[^\n无][^\n]{2,})'
    )

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not re.search(r'###?\s*取证清单|【取证清单】', blob):
            continue
        is_cup = bool(cupish.search(header) or cupish.search(blob))
        is_unveil = bool(unveil.search(header) or unveil.search(blob))
        if not (is_cup and is_unveil):
            continue
        if re.search(r'【杯赛揭幕闸】\s*触发\s*=\s*否\s*[|｜]\s*理由\s*=\s*(?!无\b)[^\s|｜]', blob):
            continue
        if undefeated.search(blob):
            # 观望场若同时残留「主不败」词也拦——须闸
            if not (gate.search(blob) and exempt_ok.search(blob) and not re.search(r'豁免\s*=\s*无\b', blob)):
                warnings.append({
                    'rule': 'lint_cup_unveiling_accuracy',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '杯赛揭幕写主/客不败须【杯赛揭幕闸】豁免=捷报伤停有源|非联赛外推硬情报；'
                        '禁纯联赛近况+让球民意 (V17.4.56)'
                    ),
                })
        if (injury_unknown.search(blob) or thin.search(blob)) and packed.search(blob) and not abandon.search(blob):
            warnings.append({
                'rule': 'lint_cup_unveiling_accuracy',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '杯赛揭幕+伤停未知/偏薄须强制比分弃权；'
                    '禁弱置信闷平三格充好看 (V17.4.56)'
                ),
            })
    return warnings


def lint_must_gather_triple(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.58：认真拆（含取证清单）须有【认真拆必采】且含伤停=、机会代理、初盘=。
    仅 WARN，不挡交卷（少改闸）。
    """
    if day and day < MUST_GATHER_DAY:
        return []

    warnings = []
    banner = re.compile(r'【认真拆必采】')
    injury = re.compile(r'伤停\s*=\s*(有源|未见|槽弱)')
    opp = re.compile(r'机会代理\s*=')
    open_line = re.compile(r'初盘\s*=\s*(真开盘|竞彩现盘|缺)')

    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not re.search(r'###?\s*取证清单|【取证清单】', blob):
            continue
        if banner.search(blob) and injury.search(blob) and opp.search(blob) and open_line.search(blob):
            continue
        missing = []
        if not banner.search(blob):
            missing.append('【认真拆必采】行')
        else:
            if not injury.search(blob):
                missing.append('伤停=有源|未见|槽弱')
            if not opp.search(blob):
                missing.append('机会代理=')
            if not open_line.search(blob):
                missing.append('初盘=真开盘|竞彩现盘|缺')
        warnings.append({
            'rule': 'lint_must_gather_triple',
            'severity': 'WARN',
            'match': header,
            'message': (
                '认真拆缺必采三件：' + '、'.join(missing) +
                '（V17.4.58；WARN only，补采抬准）'
            ),
        })
    return warnings


def lint_fetch_channel(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.78：认真拆（含取证清单）须点名接口优先通道——analysisJs / 取证通道=接口优先 / h_data|a_data。
    仅 WARN，防只开浏览器不落盘装取证。
    """
    if day and day < FETCH_CHANNEL_DAY:
        return []

    marker = re.compile(
        r'analysisJs|取证通道\s*=\s*接口优先|接口优先|h_data|a_data|data\d+\.js',
        re.I,
    )
    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not re.search(r'###?\s*取证清单|【取证清单】', blob):
            continue
        if marker.search(blob):
            continue
        warnings.append({
            'rule': 'lint_fetch_channel',
            'severity': 'WARN',
            'match': header,
            'message': (
                '认真拆取证未点名 analysisJs/接口优先（V17.4.78；WARN only；'
                '主菜应直接请求 analysisJs+detail 并落盘 _raw/）'
            ),
        })
    return warnings


def lint_deep_lock_receipt(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.40/4.51：触深让/深热警示且方向=锁* 时，须【深让可锁】。
    真开盘：初盘= + 水位=/水位路径=
    竞彩现盘：初盘=竞彩现盘 + 现盘=（水位=竞彩现盘对照可替代路径）
    走不败/降维不拦。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < DEEP_LOCK_DAY:
        return []

    lock_re = re.compile(r'方向\s*=\s*锁(主|客)|二次\s*=[^\n]*→\s*锁(主|客)')
    deep_word_re = re.compile(r'深让|深热|触深让|【深让')
    deep_ah_re = re.compile(
        r'(?:让球|亚盘|盘口|主让|客让)\s*[=:：]?\s*'
        r'(?:主[让\-]?)?-?(?:1\.5|2(?:\.0)?|2\.5|3)|'
        r'(?:客[让\+]?)?\+?(?:1\.5|2(?:\.0)?|2\.5|3)'
    )
    banner_re = re.compile(r'【深让可锁】[^\n]*')
    typed_open = re.compile(r'初盘\s*=\s*(真开盘|竞彩现盘|缺)')
    has_open = re.compile(r'初盘\s*=')
    has_water = re.compile(r'水位路径\s*=|水位\s*=')
    has_spot = re.compile(r'现盘\s*=')
    jc_open = re.compile(r'初盘\s*=\s*竞彩现盘')
    true_open = re.compile(r'初盘\s*=\s*真开盘')
    sp_home_re = re.compile(r'(?:主胜\s*SP|SP[_ ]?H|主\s*SP)\s*[=:：]?\s*(\d+\.?\d*)', re.I)
    sp_away_re = re.compile(r'(?:客胜\s*SP|SP[_ ]?A|客\s*SP)\s*[=:：]?\s*(\d+\.?\d*)', re.I)

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        lm = lock_re.search(blob)
        if not lm:
            continue
        lock_side = lm.group(1) or lm.group(2)
        deep = bool(deep_word_re.search(blob) or deep_ah_re.search(blob))
        if not deep:
            if lock_side == '主':
                sm = sp_home_re.search(blob)
                if sm and float(sm.group(1)) <= 1.35:
                    deep = True
            else:
                sm = sp_away_re.search(blob)
                if sm and float(sm.group(1)) <= 1.35:
                    deep = True
        if not deep:
            continue
        bm = banner_re.search(blob)
        if not bm:
            warnings.append({
                'rule': 'lint_deep_lock_receipt',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '深让/深热警示下锁* 须写【深让可锁】'
                    '（真开盘：初盘+水位；竞彩现盘：初盘=竞彩现盘+现盘；V17.4.51）'
                ),
            })
            continue
        line = bm.group(0)
        scope = line + '\n' + blob
        if not has_open.search(scope):
            warnings.append({
                'rule': 'lint_deep_lock_receipt',
                'severity': 'ERROR',
                'match': header,
                'message': '【深让可锁】缺 初盘= (V17.4.40/4.51)',
            })
            continue
        # ≥FLOW_FIX：按初盘类型分支校验
        if day and day >= FLOW_FIX_DAY:
            if not typed_open.search(scope):
                warnings.append({
                    'rule': 'lint_deep_lock_receipt',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '【深让可锁】须 初盘=真开盘|竞彩现盘|缺 (V17.4.51)'
                    ),
                })
                continue
            if jc_open.search(scope):
                if not has_spot.search(scope) and not re.search(
                    r'水位\s*=\s*竞彩现盘对照', scope
                ):
                    warnings.append({
                        'rule': 'lint_deep_lock_receipt',
                        'severity': 'ERROR',
                        'match': header,
                        'message': (
                            '初盘=竞彩现盘 的【深让可锁】须 现盘= '
                            '或 水位=竞彩现盘对照（禁假写撤热路径；V17.4.51）'
                        ),
                    })
                continue
            if true_open.search(scope) and not has_water.search(scope):
                warnings.append({
                    'rule': 'lint_deep_lock_receipt',
                    'severity': 'ERROR',
                    'match': header,
                    'message': (
                        '初盘=真开盘 的【深让可锁】须 水位= 或 水位路径= (V17.4.51)'
                    ),
                })
            continue
        # 旧日闸：初盘 + 水位
        missing = []
        if not has_open.search(scope):
            missing.append('初盘=')
        if not has_water.search(scope):
            missing.append('水位=')
        if missing:
            warnings.append({
                'rule': 'lint_deep_lock_receipt',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'【深让可锁】缺 {",".join(missing)}；'
                    f'A 分支须同屏初盘锚+水位路径 (V17.4.40)'
                ),
            })
    return warnings


def lint_euro_deep_away(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.33 soft#8：欧冠/欧联/欧协场若方向=锁客，须写【欧战深盘客闸】行。
    （触发阈值靠分析时判断；lint 只拦「欧战场锁客却没亮闸」。）
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < EURO_DEEP_AWAY_DAY:
        return []

    euro_re = re.compile(r'欧联|欧冠|欧协|欧罗巴|Europa|UCL|UEL')
    lock_away_re = re.compile(r'方向\s*=\s*锁客|二次\s*=[^\n]*→\s*锁客')
    gate_re = re.compile(r'欧战深盘客闸|soft#8')

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not euro_re.search(header) and not euro_re.search(blob):
            continue
        if not lock_away_re.search(blob):
            continue
        if gate_re.search(blob):
            continue
        warnings.append({
            'rule': 'lint_euro_deep_away',
            'severity': 'ERROR',
            'match': header,
            'message': (
                '欧战场写了锁客，须写【欧战深盘客闸】触发=是|否（V17.4.33 soft#8；'
                '默认客不败，豁免锁客须写豁免=）'
            ),
        })
    return warnings


def lint_dual_debut_lock(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.33 soft#9：出现双新军/双方首秀叙事且方向=锁主时，须写【双新军锁主闸】。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < DUAL_DEBUT_DAY:
        return []

    debut_re = re.compile(
        r'双新军|双方.{0,12}(首秀|新军)|欧战新军.{0,20}欧战新军|'
        r'队史首次|联赛阶段新军|双方均为.{0,10}新军'
    )
    lock_home_re = re.compile(r'方向\s*=\s*锁主|二次\s*=[^\n]*→\s*锁主')
    gate_re = re.compile(r'双新军锁主闸|soft#9')

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not debut_re.search(blob):
            continue
        if not lock_home_re.search(blob):
            continue
        if gate_re.search(blob):
            continue
        warnings.append({
            'rule': 'lint_dual_debut_lock',
            'severity': 'ERROR',
            'match': header,
            'message': (
                '双新军/双方首秀叙事下写了锁主，须写【双新军锁主闸】触发=是｜降主不败 '
                '(V17.4.33 soft#9)'
            ),
        })
    return warnings


def lint_handicap_only_channel(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.36：胜平负未开售 / 只开让球场，【出票】映射禁止写胜平负「单买主胜/复式…」；
    须见 出票通道=让球 或 映射含「让球」。
    """
    if day and day < HC_ONLY_DAY:
        return []

    unsold_re = re.compile(
        r'胜平负未开售|只开让球|JC_SP\s*=\s*未开售|JC_SP=胜平负未开售'
    )
    # 映射行里出现胜平负买法且同行/同出票块没有「让球」
    spf_buy_re = re.compile(
        r'映射[^\n]*(?:单买\s*(?:主胜|客胜|平)|复式\s*(?:主胜|客胜))'
    )
    channel_ok_re = re.compile(r'出票通道\s*=\s*让球|映射[^\n]*让球')

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if not unsold_re.search(blob):
            continue
        # 抽出票相关行
        ticket_lines = [
            ln for ln in sec['lines']
            if '【出票】' in ln or '映射' in ln or '出票通道' in ln
        ]
        ticket_blob = '\n'.join(ticket_lines) if ticket_lines else blob
        if spf_buy_re.search(ticket_blob) and not channel_ok_re.search(ticket_blob):
            warnings.append({
                'rule': 'lint_handicap_only_channel',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '胜平负未开售/只开让球场，【出票】映射禁止写单买主胜/复式胜平负；'
                    '须 出票通道=让球 且映射写让球主胜等 (V17.4.36)'
                ),
            })
            continue
        if not channel_ok_re.search(ticket_blob):
            warnings.append({
                'rule': 'lint_handicap_only_channel',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '胜平负未开售/只开让球场须写 出票通道=让球 或 映射含让球 (V17.4.36)'
                ),
            })
    return warnings


def lint_cold_upset_banner(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.37：认真拆须【冷门预防】触发=是|否。
    V17.4.51：观察骨架（无取证清单）免写。
    专闸已亮灯时禁止写触发=否；触发=是须命中= + 动作=。
    """
    if day and day < COLD_UPSET_DAY:
        return []

    banner_re = re.compile(r'【冷门预防】[^\n]*')
    trigger_yes = re.compile(r'触发\s*=\s*是')
    trigger_no = re.compile(r'触发\s*=\s*否')
    hit_re = re.compile(r'命中\s*=')
    action_re = re.compile(r'动作\s*=')
    deep_mark = re.compile(r'###?\s*取证清单|【取证清单】')

    lit_patterns = [
        (re.compile(r'【欧战深盘客闸】[^\n]*触发\s*=\s*是'), '欧战深盘客'),
        (re.compile(r'【双新军锁主闸】[^\n]*触发\s*=\s*是'), '双新军锁主'),
        (re.compile(r'verdict\s*=\s*(?:caution|dirty)', re.I), '深盘陷阱'),
        (re.compile(r'【状态碾压[^\n]*触发\s*=\s*是|状态碾压[^\n]*触发\s*=\s*是'), '状态碾压'),
        (re.compile(r'【跨市场背离[^\n]*触发\s*=\s*是|跨市场背离[^\n]*触发\s*=\s*是'), '跨市场背离'),
        (re.compile(r'排除\s*=[^\n]*假热'), '假热'),
        (re.compile(r'深让降维|深让锁主降维'), '深让降维'),
    ]

    warnings = []
    for sec in sections:
        header = sec['header']
        blob = '\n'.join(sec['lines'])
        if day and day >= FLOW_FIX_DAY and not deep_mark.search(blob):
            continue
        m = banner_re.search(blob)
        if not m:
            warnings.append({
                'rule': 'lint_cold_upset_banner',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    '认真拆须写【冷门预防】触发=是|否（观察骨架免写；V17.4.51）'
                    if (day and day >= FLOW_FIX_DAY)
                    else '须写【冷门预防】触发=是|否（V17.4.37 统一亮牌）'
                ),
            })
            continue
        line = m.group(0)
        yes = bool(trigger_yes.search(line))
        no = bool(trigger_no.search(line))
        if not yes and not no:
            warnings.append({
                'rule': 'lint_cold_upset_banner',
                'severity': 'ERROR',
                'match': header,
                'message': '【冷门预防】须含 触发=是 或 触发=否 (V17.4.37)',
            })
            continue
        if yes:
            if not hit_re.search(line) or not action_re.search(line):
                warnings.append({
                    'rule': 'lint_cold_upset_banner',
                    'severity': 'ERROR',
                    'match': header,
                    'message': '【冷门预防】触发=是 须写 命中= 与 动作= (V17.4.37)',
                })
        lit_hits = [name for pat, name in lit_patterns if pat.search(blob)]
        if lit_hits and no:
            warnings.append({
                'rule': 'lint_cold_upset_banner',
                'severity': 'ERROR',
                'match': header,
                'message': (
                    f'专闸已亮（{",".join(lit_hits)}）却写【冷门预防】触发=否；'
                    '须触发=是并命中点名 (V17.4.37)'
                ),
            })
    return warnings


def lint_hc_spf_single(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """
    V17.4.38：认真拆≥1 场时，全文须有【让球稳健推荐】（或旧名【让球胜平负单选】）；
    内容为「无」或含让球主胜/让平/让负/让球客胜。允许进 B 串，禁止冒充胜平负 A 串措辞混写。
    V17.4.52：交卷模式=研究板 时本块可免。
    """
    if day and day < HC_SPF_SINGLE_DAY:
        return []
    if len(sections) < 1 or not filepath:
        return []
    if (not day or day >= JUDGE_FIX_DAY) and _delivery_mode(filepath) == '研究板':
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return [{
            'rule': 'lint_hc_spf_single',
            'severity': 'ERROR',
            'match': filepath,
            'message': '无法读取文件做让球稳健推荐检查',
        }]

    warnings = []
    m = re.search(
        r'【(?:让球稳健推荐|让球胜平负单选)】([\s\S]*?)(?=\n【|\n## |\Z)',
        content,
    )
    if not m:
        warnings.append({
            'rule': 'lint_hc_spf_single',
            'severity': 'ERROR',
            'match': filepath,
            'message': '须有【让球稳健推荐】块（写「无」或≤3条；V17.4.38）',
        })
        return warnings
    body = m.group(1).strip()
    # 禁止在本块里写「主胜×客胜」这种胜平负串措辞冒充让球荐
    if re.search(r'(?<!让球)(主胜|客胜|平局)\s*[×x]\s*(?<!让)(主胜|客胜)', body):
        warnings.append({
            'rule': 'lint_hc_spf_single',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【让球稳健推荐】禁止用胜平负×串冒充；让球串须写让球主胜等（V17.4.38）',
        })
    if re.search(r'^无\s*$', body, re.M) or body == '无':
        return warnings
    if not re.search(r'让球主胜|让平|让负|让球客胜', body):
        warnings.append({
            'rule': 'lint_hc_spf_single',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【让球稳健推荐】非「无」时须含 让球主胜/让平/让负/让球客胜（V17.4.38）',
        })
    return warnings


def lint_today_ticket(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """
    V17.4.41：认真拆≥1 场时，全文须有【今日票面】；
    允许方案=空仓（须见空仓或弃因）；非空仓须含预算=与可买映射（单买/让球/二串等）。
    """
    if day and day < TICKET_DAY:
        return []
    if len(sections) < 1 or not filepath:
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return [{
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '无法读取文件做今日票面检查',
        }]

    warnings = []
    m = re.search(r'【今日票面】([\s\S]*?)(?=\n## |\Z)', content)
    if not m:
        warnings.append({
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '须有【今日票面】块（方案=空仓或可买腿；V17.4.41 主交卷）',
        })
        return warnings
    body = m.group(1)
    if not re.search(r'预算\s*=', body):
        warnings.append({
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【今日票面】须含 预算=（当前按实际注数；历史稿按当日规则）',
        })
    empty = bool(re.search(r'方案\s*=\s*空仓|空仓', body))
    # V17.4.71：先选【票面候选】（空仓日也要有；日闸 2026-10-13）
    if not (day and day < CANDIDATE_FIRST_DAY):
        cand_m = re.search(r'【票面候选】([^\n]*)', content)
        if not cand_m:
            warnings.append({
                'rule': 'lint_today_ticket',
                'severity': 'ERROR',
                'match': filepath,
                'message': '须有【票面候选】行（先选场再认真拆；V17.4.71）',
            })
        else:
            cand_line = cand_m.group(1)
            cand_empty = bool(re.search(r'无|候选空', cand_line))
            candidates = set(re.findall(r'(?<!\d)(\d{3})(?!\d)', cand_line))
            if not cand_empty and not candidates:
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': '【票面候选】须含三位场次编号或写无｜研究板（V17.4.71）',
                })
            cand_cap = 4 if (day and day >= LEDGER_DUAL_DAY) else 3
            if len(candidates) > cand_cap:
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': (
                        f'【票面候选】最多{cand_cap}场'
                        f'（{"V17.4.90 稳+博可≤4" if cand_cap == 4 else "V17.4.71"}）'
                    ),
                })
            deep_m = re.search(r'认真拆\s*=\s*([^\n]+)', content)
            if deep_m and candidates:
                deep_blob = deep_m.group(1)
                if not re.search(r'票面候选', deep_blob):
                    deep_nums = set(re.findall(r'(?<!\d)(\d{3})(?!\d)', deep_blob))
                    if deep_nums and deep_nums != candidates:
                        warnings.append({
                            'rule': 'lint_today_ticket',
                            'severity': 'ERROR',
                            'match': filepath,
                            'message': '认真拆须=票面候选（或写认真拆=票面候选；V17.4.71）',
                        })
            if not empty and candidates:
                ticket_nums = set()
                for tm in re.finditer(
                    r'(?:稳|博|大博|机动)\s*=[^\n]+', body
                ):
                    ticket_nums |= set(
                        re.findall(r'(?<!\d)(\d{3})(?!\d)', tm.group(0))
                    )
                outside = sorted(ticket_nums - candidates)
                if outside:
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': (
                            f'票腿场次{outside}不在【票面候选】内（V17.4.71）'
                        ),
                    })
    if day and day >= WATCH_PUSH_DAY:
        watch_ids = set()
        for sec in sections:
            if re.search(r'方向\s*=\s*观望', '\n'.join(sec['lines'])):
                mid = re.search(r'(\d{3})', sec['header'])
                if mid:
                    watch_ids.add(mid.group(1))
        if watch_ids:
            ticket_nums = set()
            for tm in re.finditer(r'(?:稳|博|大博|机动)\s*=[^\n]+', body):
                ticket_nums |= set(re.findall(r'(?<!\d)(\d{3})(?!\d)', tm.group(0)))
            hit = sorted(watch_ids & ticket_nums)
            if hit:
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': f'观望场{hit}不能进票（V17.4.99）',
                })
    if empty:
        return warnings
    # 非空仓：方案= 或 形态=一张/两张 或 稳=
    if not re.search(r'方案\s*=', body) and not re.search(
        r'形态\s*=|稳\s*=', body
    ):
        warnings.append({
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【今日票面】非空仓时须含 方案= 或 形态=/稳=（V17.4.41/4.43）',
        })
    # 可买映射：单买 / 让球 / 二串 / 腿= / 稳= / 博= / 半全场 / 比分
    if not re.search(
        r'单买|让球主胜|让平|让负|让球客胜|二串|腿\s*=|稳\s*=|博\s*=|半全场|比分',
        body,
    ):
        warnings.append({
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【今日票面】非空仓时须含可买腿（单买/让球/二串/腿=/稳=/博=/比分/半全场；V17.4.43）',
        })
    # 禁止把不败当唯一腿且无单买/让球字样
    if re.search(r'腿\s*=[^\n]*(主不败|客不败)', body) and not re.search(
        r'单买|让球主胜|让平|让负|让球客胜|稳\s*=', body
    ):
        warnings.append({
            'rule': 'lint_today_ticket',
            'severity': 'ERROR',
            'match': filepath,
            'message': '【今日票面】禁止用不败当结算腿（V17.4.41）',
        })
    # 固定预算、复式和稳腿名称限制仅用于 V18 前历史稿。
    if day and TICKET16_DAY <= day < V18_DAY:
        if (day is None or day < '2026-11-03') and re.search(r'预算\s*=\s*16', body) and not re.search(
            r'8\s*\+\s*4\s*\+\s*2\s*\+\s*2', body
        ):
            warnings.append({
                'rule': 'lint_today_ticket',
                'severity': 'ERROR',
                'match': filepath,
                'message': '预算=16须形态=8+4+2+2（V17.4.70）',
            })
        if (day is None or day < '2026-11-03') and re.search(r'10\s*\+\s*4\s*\+\s*2', body):
            warnings.append({
                'rule': 'lint_today_ticket',
                'severity': 'ERROR',
                'match': filepath,
                'message': '禁止10+4+2把多出的2元加厚稳（V17.4.70）',
            })
        dc_re = r'胜\s*\+\s*平|负\s*\+\s*平|平\s*\+\s*胜|平\s*\+\s*负'
        dc_lines = [] if not (day and day < PLAY_FREE_DAY) else re.finditer(r'(?:稳|博|大博|机动)\s*=[^\n]+', body)
        for m in dc_lines:
            line = m.group(0)
            if re.search(dc_re, line):
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': '禁止胜+平/负+平复式进票（V17.4.70）',
                })
                break
        ticket_blk = _today_ticket_block(body) or body
        for m in re.finditer(r'稳\s*=[^\n]+', ticket_blk):
            if re.search(r'主不败|客不败', m.group(0)):
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': '稳禁止写「主不败/客不败」当腿；改胜/平或让平（V17.4.91/4.70）',
                })
                break
        # V17.4.91：方向=不败 却把主胜/客胜单选塞进稳
        if not (day and day < PLAY_MAP_DAY) and sections:
            dir_by_num: dict[str, str] = {}
            for sec in sections:
                nm = re.search(r'(?:周[一二三四五六日天])?(\d{3})', sec['header'])
                if not nm:
                    continue
                blob = '\n'.join(sec['lines'])
                dm = re.search(r'方向\s*=\s*(主不败|客不败|锁主|锁客|锁平)', blob)
                if dm:
                    dir_by_num[nm.group(1)] = dm.group(1)
            for m in re.finditer(r'稳\s*=[^\n]+', ticket_blk):
                line = m.group(0)
                if re.match(r'稳\s*=\s*空', line):
                    continue
                twist = None
                for lm in re.finditer(r'(?<!\d)(\d{3})(?!\d)\s*(?:锁主\*?|主胜)(?!\s*/\s*平)', line):
                    num = lm.group(1)
                    if re.search(rf'(?<!\d){num}(?!\d)\s*胜\s*/\s*平', line):
                        continue
                    if dir_by_num.get(num) == '主不败':
                        twist = num
                        break
                if not twist:
                    for lm in re.finditer(r'(?<!\d)(\d{3})(?!\d)\s*(?:锁客\*?|客胜)(?!\s*/\s*平)', line):
                        num = lm.group(1)
                        if re.search(rf'(?<!\d){num}(?!\d)\s*(?:负|客)\s*/\s*平', line):
                            continue
                        if dir_by_num.get(num) == '客不败':
                            twist = num
                            break
                if twist:
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': (
                            f'稳腿{twist}方向=不败却写倾向单选；'
                            '改胜/平复式（V17.4.91/94）'
                        ),
                    })
                    break
        # V17.4.94：让平=只赢 1 球才中（去水≈24%），禁进稳
        if not (day and day < RANGPING_STABLE_DAY):
            for m in re.finditer(r'稳\s*=[^\n]+', ticket_blk):
                if re.search(r'让平', m.group(0)):
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': '让平禁进稳（只赢1球才中≈24%）；让平只许博/大博，稳过不了翻倍就空，禁塞让平凑倍（V17.4.94/97）',
                    })
                    break
    # V17.4.49 临场闸：票空仓免写；非空仓真下才须【临场闸】。
    # 废止「待临场确认」。XI=未确认 → 仅撤腿|降观望；已确认才保留。
    if not (day and day < LINEUP_GATE_DAY):
        has_gate = bool(re.search(r'【临场闸】|临场闸\s*=', body))
        if re.search(r'动作\s*=\s*待临场确认', body):
            warnings.append({
                'rule': 'lint_today_ticket',
                'severity': 'ERROR',
                'match': filepath,
                'message': '废止动作=待临场确认（日间 XI 拿不到，勿空转；V17.4.49）',
            })
        if not has_gate:
            # 非空仓可不强制临场闸（日间研究可先给腿）；若写了闸则按下述校验
            pass
        else:
            if not re.search(r'XI\s*=\s*(未确认|已确认)', body):
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': '【临场闸】须含 XI=未确认|已确认（V17.4.49）',
                })
            xi_unconfirmed = bool(re.search(r'XI\s*=\s*未确认', body))
            action_keep = bool(re.search(r'动作\s*=\s*保留\b', body))
            if xi_unconfirmed and action_keep:
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': 'XI=未确认 禁止动作=保留（须撤腿|降观望|改空仓；V17.4.49）',
                })
            if xi_unconfirmed and not re.search(r'动作\s*=\s*(撤腿|降观望)', body):
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': '临场闸 XI=未确认 → 动作须撤腿|降观望（V17.4.49）',
                })
    # V17.4.76：过关禁同场两腿；稳让胜(主-N)须主推/大博净胜≥N+1（日闸 2026-10-15）
    if not empty and not (day and day < TICKET_CROSS_DAY):
        from collections import Counter

        def _ticket_legs(line: str) -> str:
            """只取玩法腿字段，忽略乘积/备注里的编号（如「012让胜不双叠」）。"""
            parts = re.split(r'[｜|]', line)
            return parts[1].strip() if len(parts) >= 2 else line

        for m in re.finditer(r'(?:稳|博|大博)\s*=[^\n]+', body):
            line = m.group(0)
            if '单场复合' in line:
                continue
            nums = re.findall(r'(?<!\d)(\d{3})(?!\d)', _ticket_legs(line))
            dup = [n for n, c in Counter(nums).items() if c >= 2]
            if dup:
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': (
                        f'过关串禁止同场两腿（编号{dup}）；博默认跨场'
                        f'（V17.4.76）'
                    ),
                })
                break

        if not day or day >= V18_DAY:
            return warnings

        def _primary_score_for(num: str):
            """主推比分：该场 ## 节 Top3 首格 → 汇总表比分列首格 → 大博比分。"""
            # 必须锚 ## 标题，禁从文首「票面候选｜012」漂到下一场 Top3
            sec_pat = (
                rf'(?:^|\n)##[^\n]*(?:周[一二三四五六日天])?{num}\b'
                rf'[\s\S]{{0,6000}}?'
                rf'【比分推荐\s*[·・]?\s*Top3】\s*([^\n]+)'
            )
            sm = re.search(sec_pat, content)
            if sm:
                sc = re.search(r'(\d+)\s*[-:：]\s*(\d+)', sm.group(1))
                if sc:
                    return int(sc.group(1)), int(sc.group(2))
            # 汇总表：| 周四012 | … | 比分列(index 7) |
            for row in re.finditer(
                rf'\|\s*(?:周[一二三四五六日天])?{num}\s*\|[^\n]+', content
            ):
                cells = [c.strip() for c in row.group(0).split('|')]
                if len(cells) >= 9:
                    sc = re.search(r'(\d+)\s*[-:：]\s*(\d+)', cells[7])
                    if sc:
                        return int(sc.group(1)), int(sc.group(2))
            for bm in re.finditer(r'大博\s*=[^\n]+', body):
                bl = bm.group(0)
                legs = _ticket_legs(bl)
                if num not in legs:
                    continue
                sc = re.search(
                    rf'{num}[^\n]{{0,40}}?比分\s*(\d+)\s*[-:：]\s*(\d+)', legs
                ) or re.search(
                    rf'比分\s*(\d+)\s*[-:：]\s*(\d+)', legs
                )
                if sc:
                    return int(sc.group(1)), int(sc.group(2))
            return None

        for m in re.finditer(r'稳\s*=[^\n]+', body):
            line = _ticket_legs(m.group(0))
            for hm in re.finditer(
                r'(?<!\d)(\d{3})(?!\d)[^\n]{0,30}?让胜\s*\(\s*主\s*-\s*(\d+)\s*\)',
                line,
            ):
                num, n = hm.group(1), int(hm.group(2))
                need = n + 1
                sc = _primary_score_for(num)
                if not sc:
                    continue
                h, a = sc
                margin = h - a
                if margin < need:
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': (
                            f'{num}稳含让胜(主-{n})但主推比分{h}-{a}'
                            f'净胜{margin}<{need}（让平/穿档；V17.4.76）'
                        ),
                    })
        # 大博比分与同场稳让胜冲突
        for bm in re.finditer(r'大博\s*=[^\n]+', body):
            legs = _ticket_legs(bm.group(0))
            sc_m = re.search(
                r'(?<!\d)(\d{3})(?!\d)[^\n]{0,40}?比分\s*(\d+)\s*[-:：]\s*(\d+)',
                legs,
            )
            if not sc_m:
                continue
            num, h, a = sc_m.group(1), int(sc_m.group(2)), int(sc_m.group(3))
            margin = h - a
            for sm in re.finditer(r'稳\s*=[^\n]+', body):
                sl = _ticket_legs(sm.group(0))
                hm = re.search(
                    rf'(?<!\d){num}(?!\d)[^\n]{{0,30}}?让胜\s*\(\s*主\s*-\s*(\d+)\s*\)',
                    sl,
                )
                if not hm:
                    continue
                n = int(hm.group(1))
                if margin < n + 1:
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': (
                            f'大博{num}比分{h}-{a}与稳让胜(主-{n})冲突'
                            f'（净胜须≥{n + 1}；V17.4.76）'
                        ),
                    })
        # V17.4.77：大博精确比分仅尖可选（WARN，不拦交卷）；4.84 起玩法不限
        if not (day and day < SCORE_PACK_DAY) and (day and day < PLAY_FREE_DAY):
            for bm in re.finditer(r'大博\s*=[^\n]+', body):
                line = bm.group(0)
                if re.search(r'比分\s*\d+\s*[-:：]\s*\d+|比分\d', line):
                    if not re.search(r'尖可选|仅尖|研究向比分', line):
                        warnings.append({
                            'rule': 'lint_today_ticket',
                            'severity': 'WARN',
                            'match': filepath,
                            'message': (
                                '大博含精确比分：默认优先让球/进球；'
                                '比分仅尖可选（可标尖可选；V17.4.77）'
                            ),
                        })
                        break
    # V17.4.79：CAUTION禁稳；客热第二腿禁稳；让负进稳须净胜≥2（日闸 2026-10-19）
    if not empty and not (day and day < TICKET_STABLE_DAY):
        def _block_for_num(num: str) -> str:
            m = re.search(
                rf'##\s*[^\n]*?(?<!\d){num}(?!\d)[^\n]*\n([\s\S]*?)(?=\n## |\Z)',
                content,
            )
            return m.group(0) if m else ''

        def _spf_triple(blob: str):
            m = re.search(
                r'现SP\s*=\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)',
                blob,
            )
            if not m:
                return None
            return float(m.group(1)), float(m.group(2)), float(m.group(3))

        def _away_hot(blob: str) -> bool:
            sp = _spf_triple(blob)
            if not sp:
                return False
            h, d, a = sp
            return a < h and a < d

        def _leg_is_awayish(leg: str) -> bool:
            if re.search(r'让胜', leg):
                return False
            return bool(re.search(r'锁客|客胜|(?<![主让])客(?!\s*不败)|让负', leg))

        for m in re.finditer(r'稳\s*=[^\n]+', body):
            line = m.group(0)
            parts = re.split(r'[｜|]', line)
            legs_field = parts[1].strip() if len(parts) >= 2 else line
            nums = re.findall(r'(?<!\d)(\d{3})(?!\d)', legs_field)
            for num in nums:
                blob = _block_for_num(num)
                if not blob:
                    continue
                if re.search(r'动作\s*=\s*(CAUTION|STOP)|弱置信\s*=\s*是', blob):
                    warnings.append({
                        'rule': 'lint_today_ticket',
                        'severity': 'ERROR',
                        'match': filepath,
                        'message': (
                            f'{num}为 CAUTION/STOP/弱置信，禁止进稳'
                            f'（最多博/大博；V17.4.79）'
                        ),
                    })
            # 第二腿客热
            if re.search(r'[×xX]', legs_field):
                segs = re.split(r'[×xX]', legs_field)
                if len(segs) >= 2:
                    second = segs[1].strip()
                    m2 = re.search(r'(?<!\d)(\d{3})(?!\d)', second)
                    if m2 and _leg_is_awayish(second):
                        n2 = m2.group(1)
                        blob2 = _block_for_num(n2)
                        if blob2 and _away_hot(blob2):
                            warnings.append({
                                'rule': 'lint_today_ticket',
                                'severity': 'ERROR',
                                'match': filepath,
                                'message': (
                                    f'稳第二腿{n2}为客热锁客/客胜/让负，禁进稳'
                                    f'（改换腿/降博；V17.4.79）'
                                ),
                            })
            # 让负进稳须净胜≥2
            for seg in re.split(r'[×xX]', legs_field):
                if not re.search(r'让负', seg):
                    continue
                mn = re.search(r'(?<!\d)(\d{3})(?!\d)', seg)
                if not mn:
                    continue
                num = mn.group(1)
                blob = _block_for_num(num)
                if not blob:
                    continue
                mid_or_blow = bool(re.search(
                    r'净胜档\s*=\s*(中胜|屠杀)', blob
                ))
                # 比分篮任一带客净≥2（0-2/0-3/1-3…；1-2 净1不够）
                basket_ge2 = bool(re.search(
                    r'(?<!\d)(?:0-[2-9]|1-[3-9]|2-[4-9]|[3-9]-[5-9])(?!\d)',
                    blob,
                ))
                if mid_or_blow or basket_ge2:
                    continue
                warnings.append({
                    'rule': 'lint_today_ticket',
                    'severity': 'ERROR',
                    'match': filepath,
                    'message': (
                        f'{num}让负进稳须净胜档中胜/屠杀或比分篮客净≥2'
                        f'（V17.4.79）'
                    ),
                })
    return warnings


def lint_score_pack(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.77：锁* / 【深让可锁】 / 净胜档含屠杀 且已出比分篮（非弃权）
    → 三格至少一格净胜≥3（锁主看主净胜，锁客看客净胜）。WARN。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < SCORE_PACK_DAY:
        return []
    warnings = []
    for sec in sections:
        blob = '\n'.join(sec.get('lines') or [])
        header = sec.get('header') or ''
        # 只认方向原子，禁「禁锁客/双新军锁主闸/挡锁客」等旁文
        lock_home = bool(re.search(
            r'(?:方向|推方向|冻向)\s*=\s*锁主|锁主\*', blob
        ))
        lock_away = bool(re.search(
            r'(?:方向|推方向|冻向)\s*=\s*锁客|锁客\*', blob
        ))
        trigger = bool(
            lock_home
            or lock_away
            or re.search(r'【深让可锁】', blob)
            or re.search(r'净胜档\s*=[^\n]*屠杀', blob)
        )
        if not trigger:
            continue
        top = None
        lines = sec.get('lines') or []
        for i, line in enumerate(lines):
            if '【比分推荐' in line and 'Top3' in line:
                top = line
                if i + 1 < len(lines) and not re.search(
                    r'\d+\s*[-:：]\s*\d+', line
                ):
                    top = line + ' ' + lines[i + 1]
                break
        if not top:
            continue
        if re.search(r'比分弃权|弃权', top):
            continue
        scores = [
            (int(a), int(b))
            for a, b in re.findall(r'(\d+)\s*[-:：]\s*(\d+)', top)
        ]
        if len(scores) < 1:
            continue
        ok = False
        if lock_home and not lock_away:
            ok = any(h - a >= 3 for h, a in scores)
            need = '主净胜≥3'
        elif lock_away and not lock_home:
            ok = any(a - h >= 3 for h, a in scores)
            need = '客净胜≥3'
        else:
            # 深让可锁/屠杀但方向写不败：任一侧净胜≥3 即可
            ok = any(abs(h - a) >= 3 for h, a in scores)
            need = '净胜≥3'
        if not ok:
            shown = '/'.join(f'{h}-{a}' for h, a in scores[:4])
            warnings.append({
                'rule': 'lint_score_pack',
                'severity': 'WARN',
                'match': header[:50],
                'message': (
                    f'比分篮[{shown}]缺{need}格'
                    f'（锁*/深让可锁/屠杀档；V17.4.77）'
                ),
            })
    return warnings


def _parse_lambdas(blob: str):
    """从场次段提取 (λ_H, λ_A)；找不到返回 None。"""
    m_h = re.search(r'λ_H\s*=\s*(\d+(?:\.\d+)?)', blob)
    m_a = re.search(r'λ_A\s*=\s*(\d+(?:\.\d+)?)', blob)
    if not (m_h and m_a):
        return None
    lh, la = float(m_h.group(1)), float(m_a.group(1))
    if lh <= 0 or la <= 0:
        return None
    return lh, la


def _parse_direction_word(blob: str):
    """从场次段提取方向原子（兼容 方向=/冻向=/推方向=）。"""
    m = re.search(
        r'(?:方向|冻向|推方向)\s*=\s*(锁主|锁客|锁平|主不败|客不败|观望)', blob)
    return m.group(1) if m else None


def lint_mirror_direction(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.100：λ 镜像场（相对差 < MIRROR_LAMBDA_REL）禁单边档。

    镜像场 = 「没有优势侧」的量化判据（V17.4.99 落地）：
    方向只能观望（或用户指定时平局打底），禁按叙事冻主不败/客不败/锁单边。
    依据：2026-11-23 蒙扎 λ 2.04/2.02 冻客不败，3-0 穿（miss_class=A，
    反证已识别未吸收）；08-27 塞尔塔/费伦茨同族（V17.4.21 修过一次，换皮复发）。
    触发时正文须写一行 λ_mirror=触发｜相对差=X%。
    """
    if not day or day < MIRROR_DIRECTION_DAY:
        return []
    out = []
    for sec in sections:
        blob = '\n'.join(sec.get('lines') or [])
        header = sec.get('header') or ''
        lam = _parse_lambdas(blob)
        if not lam:
            continue
        lh, la = lam
        rel = abs(lh - la) / max(lh, la)
        if rel >= MIRROR_LAMBDA_REL:
            continue
        dir_word = _parse_direction_word(blob)
        if dir_word in ('主不败', '客不败', '锁主', '锁客'):
            out.append({
                'rule': 'lint_mirror_direction',
                'severity': 'ERROR',
                'match': header[:50],
                'message': (
                    f'λ_H={lh:.2f}/λ_A={la:.2f} 相对差 {rel*100:.1f}%'
                    f'（镜像场）却冻 {dir_word}；只许观望或平局打底，'
                    f'须写一行 λ_mirror=触发｜相对差={rel*100:.1f}%（V17.4.100）'
                ),
            })
    return out


def lint_massacre_bracket(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.100（承 V17.4.26/4.77，升 ERROR）：屠杀旁格强制。

    让球 ≥1 球、让球侧 = λ 优势侧、非镜像、方向非观望且已给比分篮时，
    篮（保守Top / Top3 / 旁挂）至少一格该侧 净胜≥2 且总分≥3
    （3-1/3-0/4-0/4-1 族；2-0 不算，它属于主篮而非旁格）。
    依据：11-23 布伦特福德 4-0（篮 1-0/1-1/0-0/2-0 无格）；
    11-20 特鲁瓦 3-1（篮 1-1/1-0/2-1/0-1 无格）；
    08-27 萨尔茨堡 3-0 / 安德莱 3-0 旁漏格、比尔森 4-1 靠旁挂救——同类 ≥3。
    """
    if not day or day < MASSACRE_BRACKET_DAY:
        return []
    out = []
    for sec in sections:
        blob = '\n'.join(sec.get('lines') or [])
        header = sec.get('header') or ''
        lam = _parse_lambdas(blob)
        if not lam:
            continue
        lh, la = lam
        if abs(lh - la) / max(lh, la) < MIRROR_LAMBDA_REL:
            continue  # 镜像场交给 lint_mirror_direction
        dir_word = _parse_direction_word(blob)
        if dir_word == '观望':
            continue
        m_hc = re.search(r'让\s*([+-]\d+(?:\.\d+)?)', blob)
        if not m_hc:
            continue
        hc = float(m_hc.group(1))
        if hc <= -1 and lh > la:
            need_side, need = '主', '主净胜≥2且总分≥3'
        elif hc >= 1 and la > lh:
            need_side, need = '客', '客净胜≥2且总分≥3'
        else:
            continue  # 让球侧与 λ 优势侧不一致，不在本规则范围
        # 比分篮：保守Top / Top3 / 旁挂行
        score_lines = [
            ln for ln in (sec.get('lines') or [])
            if re.search(r'保守Top|Top\s*3|【比分推荐|比分[^=]*=', ln) or re.search(r'旁\s*\d', ln)
        ]
        if not score_lines:
            continue  # 比分弃权，不检查
        scores = [
            (int(a), int(b))
            for ln in score_lines
            for a, b in re.findall(r'(\d+)\s*[-:：]\s*(\d+)', ln)
        ]
        if not scores:
            continue
        if need_side == '主':
            ok = any(h - a >= 2 and h + a >= 3 for h, a in scores)
        else:
            ok = any(a - h >= 2 and h + a >= 3 for h, a in scores)
        if not ok:
            shown = '/'.join(f'{h}-{a}' for h, a in scores[:4])
            out.append({
                'rule': 'lint_massacre_bracket',
                'severity': 'ERROR',
                'match': header[:50],
                'message': (
                    f'比分篮[{shown}]缺{need}屠杀旁格'
                    f'（让球{hc:+g}且{need_side}为λ优势侧；红牌/门将神扑外'
                    f'让球方屠杀须有逃生格；V17.4.100 承 4.26/4.77）'
                ),
            })
    return out


def lint_direction_vs_model(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    V17.4.100 shadow（WARN，同类≥2 才立硬闸）：方向档允许集不含 p_model 最高项。

    证据积累器：方向档吃叙事压边而概率只当陪审时点名。
    依据：11-23 蒙扎 p_model 主 40.1% 为三项最高却冻客不败（实战主胜 3-0）。
    """
    if not day or day < MODEL_ARGMAX_DAY:
        return []
    out = []
    allowed_map = {
        '锁主': {'H'}, '主不败': {'H', 'D'}, '锁平': {'D'},
        '客不败': {'D', 'A'}, '锁客': {'A'},
    }
    side_idx = {'H': 0, 'D': 1, 'A': 2}
    for sec in sections:
        blob = '\n'.join(sec.get('lines') or [])
        header = sec.get('header') or ''
        dir_word = _parse_direction_word(blob)
        if dir_word not in allowed_map:
            continue  # 观望/缺方向不查
        pm = re.search(
            r'p_model[^\d]*?(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)',
            blob)
        if not pm:
            continue
        try:
            probs = [float(pm.group(i)) for i in (1, 2, 3)]
        except ValueError:
            continue
        if sum(probs) <= 0:
            continue
        argmax_side = ['H', 'D', 'A'][probs.index(max(probs))]
        if argmax_side not in allowed_map[dir_word]:
            label = {'H': '主', 'D': '平', 'A': '客'}[argmax_side]
            out.append({
                'rule': 'lint_direction_vs_model',
                'severity': 'WARN',
                'match': header[:50],
                'message': (
                    f'p_model {label} {max(probs):.1f}% 为三项最高，'
                    f'方向档 {dir_word} 允许集不含{label}——逆模型压边，'
                    f'须点名反证为何盖过模型，否则降观望（V17.4.100 shadow）'
                ),
            })
    return out


def lint_summary_table(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """
    V17.4.34 + V17.4.57：认真拆 ≥1 场时，全文须有固定列表头的全场汇总表。
    必含列：编号、对阵、排除、推方向、倾向（或单子倾向）、比分（或推比分/主次防）、进球（或推进球）。
    ≥ SUMMARY_HC_COL_DAY：另须「让球胜平负」列。
    """
    if day and day < SUMMARY_TABLE_DAY:
        return []
    if len(sections) < 1:
        return []

    path = filepath
    if not path:
        return []
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return [{
            'rule': 'lint_summary_table',
            'severity': 'ERROR',
            'match': path,
            'message': '无法读取文件做汇总表检查',
        }]

    warnings = []
    # 倾向｜单子倾向；比分｜推比分｜主/次/防；进球｜推进球
    lean_col = r'(倾向|单子倾向)'
    score_col = r'(比分|推比分|主\s*/\s*次\s*/\s*防)'
    goals_col = r'(进球|推进球)'
    header_ok = bool(re.search(
        rf'\|\s*编号\s*\|[^\n]*对阵[^\n]*排除[^\n]*推方向[^\n]*{lean_col}[^\n]*{score_col}[^\n]*{goals_col}',
        content,
    ))
    # 兼容无管道、空格分隔声明（旧稿）
    if not header_ok:
        header_ok = bool(re.search(
            rf'编号\s+对阵\s+排除\s+推方向\s+{lean_col}\s+{score_col}',
            content,
        )) and bool(re.search(goals_col, content))

    # V17.4.57：新列可插在倾向与比分之间，或表头任意位置出现「让球胜平负」
    need_hc = (not day) or (day >= SUMMARY_HC_COL_DAY)
    if header_ok and need_hc:
        # 更严：编号…推方向…倾向…让球胜平负…比分…进球
        hc_ok = bool(re.search(
            rf'\|\s*编号\s*\|[^\n]*对阵[^\n]*排除[^\n]*推方向[^\n]*{lean_col}[^\n]*让球胜平负[^\n]*{score_col}[^\n]*{goals_col}',
            content,
        )) or bool(re.search(
            rf'编号\s+对阵\s+排除\s+推方向\s+{lean_col}\s+让球胜平负\s+{score_col}',
            content,
        ))
        if not hc_ok:
            warnings.append({
                'rule': 'lint_summary_table',
                'severity': 'ERROR',
                'match': '全文',
                'message': (
                    '缺【全场汇总表】让球列：编号|对阵|排除|推方向|倾向|让球胜平负|比分|进球 '
                    '(V17.4.57；SUMMARY_HC_COL_DAY=2026-09-23)'
                ),
            })
            return warnings

    if not header_ok:
        warnings.append({
            'rule': 'lint_summary_table',
            'severity': 'ERROR',
            'match': '全文',
            'message': (
                '缺【全场汇总表】固定列：编号|对阵|排除|推方向|倾向|让球胜平负|比分|进球 '
                '(V17.4.34/4.57；须在 TOP/二串一之前；旧列名单子倾向/推比分/推进球仍认)'
            ),
        })
        return warnings

    if (not day) or (day >= SUMMARY_FORCED_COL_DAY):
        warnings += _lint_forced_col(content, day)
        if any(w['severity'] == 'ERROR' for w in warnings):
            return warnings

    # 粗检：表体行数（以 | 周四/周一… 或纯编号行）不少于认真拆场数的一半（防空表）
    body_rows = len(re.findall(r'\|\s*(周[一二三四五六日]\d{3}|\d{3})\s*\|', content))
    if body_rows < max(1, len(sections) // 2):
        warnings.append({
            'rule': 'lint_summary_table',
            'severity': 'WARN',
            'match': '全文',
            'message': f'汇总表数据行偏少（约{body_rows}行 vs 解析{len(sections)}场），请核对是否场场入表',
        })
    return warnings


def _lint_forced_col(content: str, day: str | None = None) -> list[dict]:
    """V17.4.68：汇总表「强制」列每行 单选/a/b/c；倾向≠不定须一致；比分非弃权须=比分篮（同序）。
    V17.4.99：观望行强制=不定；没有一侧禁止硬装。"""
    def err(match, msg):
        return {'rule': 'lint_summary_table', 'severity': 'ERROR', 'match': match, 'message': msg + '（V17.4.68）'}

    lines = content.splitlines()
    hdr_i = next((i for i, l in enumerate(lines)
                  if re.match(r'\s*\|\s*编号\s*\|', l) and '让球胜平负' in l), None)
    if hdr_i is None:
        return []
    cols = [c.strip() for c in lines[hdr_i].strip().strip('|').split('|')]
    if '强制' not in cols:
        return [err('全文', '缺【全场汇总表】强制列：有倾向写单选/a/b/c；观望写不定')]
    ci, li, si = cols.index('强制'), next(i for i, c in enumerate(cols) if '倾向' in c), \
        next(i for i, c in enumerate(cols) if re.match(r'(比分|推比分|主\s*/\s*次\s*/\s*防)', c))
    di = next((i for i, c in enumerate(cols) if '推方向' in c), None)
    watch = bool(day and day >= WATCH_PUSH_DAY)
    out = []
    for l in lines[hdr_i + 2:]:
        if not l.strip().startswith('|'):
            break
        cells = [c.strip() for c in l.strip().strip('|').split('|')]
        if len(cells) <= ci:
            out.append(err(cells[0], '汇总表行缺强制列'))
            continue
        pushed = cells[di] if di is not None and len(cells) > di else ''
        if watch and pushed == '观望':
            if cells[li] != '不定' or cells[ci] != '不定':
                out.append(err(cells[0], '观望场倾向和强制都须为不定，禁止硬装'))
            continue
        if watch and cells[li] == '不定' and pushed in ('主不败', '客不败', '锁主', '锁客', '锁平'):
            out.append(err(cells[0], '没有一侧禁止硬装成不败或锁，方向改观望、强制写不定'))
            continue
        if not day or day >= V18_DAY:
            raw = cells[ci]
            if raw in ('未估', '弃权'):
                continue
            m18 = re.fullmatch(
                r'(主胜|平|客胜)(?:\s*/\s*(?:(未估|弃权)|((?:\d+-\d+\s*/\s*){2}\d+-\d+)))?',
                raw,
            )
            if not m18:
                out.append(err(cells[0], f"V18 强制列非法 '{raw}'（单选后可跟三格或未估/弃权；观望写不定）"))
                continue
            lean = cells[li]
            if lean in ('主胜', '平', '客胜') and lean != m18.group(1):
                out.append(err(cells[0], f'强制单选 {m18.group(1)} ≠ 倾向 {lean}'))
            if not re.search(r'未估|弃权', cells[si]):
                pack = re.findall(r'\d+-\d+', cells[si])
                forced18 = re.findall(r'\d+-\d+', m18.group(3) or '')
                if pack and pack != forced18:
                    out.append(err(cells[0], f"强制三格 {'/'.join(forced18)} ≠ 比分篮 {'/'.join(pack)}"))
            continue
        m = re.fullmatch(r'(主胜|平|客胜)((?:\s*/\s*\d+-\d+){3})', cells[ci])
        forced = re.findall(r'\d+-\d+', m.group(2)) if m else []
        if not m or len(set(forced)) != 3:
            out.append(err(cells[0], f"强制列非法 '{cells[ci]}'（须 主胜|平|客胜/a/b/c 三格不重复，禁不定/弃权）"))
            continue
        lean = cells[li]
        if lean in ('主胜', '平', '客胜') and lean != m.group(1):
            out.append(err(cells[0], f'强制单选 {m.group(1)} ≠ 倾向 {lean}'))
        if '弃权' not in cells[si]:
            pack = re.findall(r'\d+-\d+', cells[si])
            if pack and pack != forced:
                out.append(err(cells[0], f"强制三格 {'/'.join(forced)} ≠ 比分篮 {'/'.join(pack)}"))
    return out


def infer_winner_from_score(score: str) -> str | None:
    """从比分推断1X2结果。如 '2-1'→主胜, '1-2'→客胜, '1-1'→平。"""
    score = score.strip()
    m = re.match(r'(\d+)\s*[-:：]\s*(\d+)', score)
    if not m:
        return None
    home, away = int(m.group(1)), int(m.group(2))
    if home > away:
        return '主胜'
    elif home < away:
        return '客胜'
    else:
        return '平'


def lint_direction_score_consistency(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    4.22.3 方向原子与比分三格一致性检查。
    主不败篮不得含客胜比分；客不败篮不得含主胜比分。
    """
    DIRECTION_SCORE_DAY = "2026-09-09"
    if day and day < DIRECTION_SCORE_DAY:
        return []

    allowed = {
        '锁主': {'主胜'},
        '锁客': {'客胜'},
        '锁平': {'平'},
        '主不败': {'主胜', '平'},
        '客不败': {'客胜', '平'},
        '主胜': {'主胜'},
        '客胜': {'客胜'},
        '平局': {'平'},
    }

    warnings = []
    for sec in sections:
        lines = sec['lines']
        header = sec['header']

        # 提取方向
        direction = None
        for line in lines:
            if '方向｜倾向｜比分' in line or '方向｜' in line:
                if '主不败' in line:
                    direction = '主不败'
                elif '客不败' in line:
                    direction = '客不败'
                elif '锁主' in line:
                    direction = '锁主'
                elif '锁客' in line:
                    direction = '锁客'
                elif '锁平' in line:
                    direction = '锁平'
                elif '主胜' in line and '倾向' not in line:
                    direction = '主胜'
                elif '客胜' in line and '倾向' not in line:
                    direction = '客胜'
                elif '平局' in line:
                    direction = '平局'
                break

        if not direction:
            continue

        # 提取比分（从 方向｜倾向｜比分 行或 单格 行）
        scores = []
        for line in lines:
            # 匹配 "方向｜倾向｜比分" 行中的比分
            if '方向｜倾向｜比分' in line or '方向｜' in line:
                # 提取主/次/防后面的比分，如 "2-0 主 / 1-0 次 / 1-1 防"
                score_pattern = r'(\d+\s*[-:：]\s*\d+)\s*[主次防]'
                scores = re.findall(score_pattern, line)
                if scores:
                    break
            # 匹配 "单格：2-0 / 1-0 / 1-1"
            if line.strip().startswith('单格：'):
                score_pattern = r'(\d+\s*[-:：]\s*\d+)'
                scores = re.findall(score_pattern, line)
                if scores:
                    break

        if not scores:
            continue

        # 检查每个比分是否在允许集内
        allowed_set = allowed.get(direction, set())
        for s in scores:
            winner = infer_winner_from_score(s)
            if winner and winner not in allowed_set:
                warnings.append({
                    'rule': 'lint_direction_score_consistency',
                    'severity': 'ERROR',
                    'match': header,
                    'message': f"{direction} 篮含 {s}({winner})，违反 V17.4.22.3 允许集"
                })
                break  # 一个section只报一次

    return warnings



def lint_process_sidecar(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """V17.4.72：票面候选须有 01a 旁稿与过程= 链（日闸 PROCESS_FILE_DAY；缺项 WARN）。"""
    import os
    warnings = []
    if day and day < PROCESS_FILE_DAY:
        return warnings
    if not filepath:
        return warnings
    try:
        content = open(filepath, encoding="utf-8").read()
    except OSError:
        return warnings
    cand_m = re.search(r"【票面候选】([^\n]*)", content)
    if not cand_m:
        return warnings
    cand_line = cand_m.group(1)
    if re.search(r"无|候选空|研究板", cand_line) and not re.findall(r"(?<!\d)(\d{3})(?!\d)", cand_line):
        return warnings
    candidates = sorted(set(re.findall(r"(?<!\d)(\d{3})(?!\d)", cand_line)))
    if not candidates:
        return warnings
    day_dir = os.path.dirname(os.path.abspath(filepath))
    for num in candidates:
        link_pat = rf"过程\s*=\s*01a-认真拆-{num}\.md"
        if not re.search(link_pat, content):
            warnings.append({
                "rule": "lint_process_sidecar",
                "severity": "WARN",
                "match": f"候选{num}",
                "message": f"01 须链 过程=01a-认真拆-{num}.md（V17.4.72）",
            })
        side = os.path.join(day_dir, f"01a-认真拆-{num}.md")
        if not os.path.isfile(side):
            warnings.append({
                "rule": "lint_process_sidecar",
                "severity": "WARN",
                "match": f"候选{num}",
                "message": f"缺过程旁稿 01a-认真拆-{num}.md（V17.4.72）",
            })
            continue
        try:
            side_txt = open(side, encoding="utf-8").read()
        except OSError:
            warnings.append({
                "rule": "lint_process_sidecar",
                "severity": "WARN",
                "match": f"候选{num}",
                "message": f"无法读取 01a-认真拆-{num}.md",
            })
            continue
        for title in ("【近况比分表】", "【赛程前后】", "【排除因果】", "【反剧本因果】"):
            if title not in side_txt:
                warnings.append({
                    "rule": "lint_process_sidecar",
                    "severity": "WARN",
                    "match": f"01a-{num}",
                    "message": f"01a 缺 {title}（V17.4.72）",
                })
        if not (day and day < STYLE_FETCH_DAY) and "【三页取证】" not in side_txt:
            warnings.append({
                "rule": "lint_process_sidecar",
                "severity": "WARN",
                "match": f"01a-{num}",
                "message": "01a 缺【三页取证】教练=｜裁判=｜猫=（只摘事实·标已核/待证；V17.4.86）",
            })
    return warnings


def lint_hub_pairing(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """V17.4.80：① 低结构(draw_priority)场最多进 1 张票；② 认真拆排主胜/客胜须【强弱对位】且打得到=否。"""
    warnings = []
    if day and day < HUB_PAIR_DAY:
        return warnings
    if not (day and day < INJURY_CORE_DAY):
        for sec in sections:
            blob = '\n'.join(sec['lines'])
            em = re.search(r'排除\s*=\s*(主胜|客胜)\s*[｜|]\s*理由\s*=([^｜|\n]*)', blob)
            if not em or not re.search(r'伤|缺阵|名单|资格', em.group(2)):
                continue
            cm = re.search(r'【伤停排除】[^\n]*', blob)
            ok = cm and all(
                re.search(rf'{k}\s*=\s*(?!缺|无|—|-)[^｜|\n]+', cm.group(0)) for k in ('核心缺', '打不了')
            )
            if not ok:
                warnings.append({
                    'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                    'message': (
                        f'排除={em.group(1)} 理由靠伤停：须写【伤停排除】核心缺=…｜打不了=…，'
                        '写不出改暂缓（V17.4.92）'
                    ),
                })
            elif day and day < V18_DAY and not re.search(r'缺几场\s*=\s*新缺', cm.group(0)):
                warnings.append({
                    'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                    'message': (
                        f'排除={em.group(1)} 【伤停排除】须 缺几场=新缺（核心在上一场阵容）；'
                        '旧缺/资格限制/待证改近况理由或暂缓（V17.4.93）'
                    ),
                })
    for sec in sections:
        blob = '\n'.join(sec['lines'])
        if '【取证清单】' not in blob:
            continue
        m = re.search(r'排除\s*=\s*(主胜|客胜)', blob)
        if not m:
            continue
        pm = re.search(r'【强弱对位】[^\n]*', blob)
        if not pm:
            warnings.append({
                'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                'message': f'排除={m.group(1)} 须写【强弱对位】被排方强项=…｜对方弱项=…｜打得到=否（V17.4.80）',
            })
        elif re.search(r'打得到\s*=\s*是', pm.group(0)):
            warnings.append({
                'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                'message': f'被排方强项打得到对方弱项，禁排{m.group(1)}；改暂缓或换侧（V17.4.80）',
            })
        elif not re.search(r'打得到\s*=\s*否', pm.group(0)):
            warnings.append({
                'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                'message': '【强弱对位】须写 打得到=否|是（V17.4.80）',
            })
    if not day or day >= V18_DAY:
        return warnings
    if not filepath:
        return warnings
    try:
        content = open(filepath, encoding='utf-8').read()
    except OSError:
        return warnings
    tickets = []
    ticket_blk = _today_ticket_block(content) or content
    for tm in re.finditer(r'(?:稳|博|大博|机动|尖可选)\s*=[^\n]+', ticket_blk):
        parts = re.split(r'[｜|]', tm.group(0))
        legs = parts[1] if len(parts) >= 2 else tm.group(0)
        nums = set(re.findall(r'(?<!\d)(\d{3})(?!\d)', legs))
        if nums:
            tickets.append(nums)
    for sec in sections:
        blob = '\n'.join(sec['lines'])
        nm = re.search(r'(?:周[一二三四五六日天])?(\d{3})', sec['header'])
        if not nm:
            continue
        low = bool(re.search(r'触发\s*=\s*draw_priority', blob))
        if not low:
            sp = re.search(r'现SP\s*=\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)', blob)
            low = bool(sp) and compute_structure_tag(*map(float, sp.groups())) == 'draw_priority'
        if not low:
            continue
        n = sum(1 for t in tickets if nm.group(1) in t)
        named_ok = bool(re.search(r'共胆\s*=\s*[^\n]*点名', content))
        if n >= 2 and not named_ok:
            warnings.append({
                'rule': 'lint_hub_pairing', 'severity': 'ERROR', 'match': sec['header'],
                'message': f'低结构场{nm.group(1)}进了{n}张票，最多1张，禁当共同胆（V17.4.80；点名共胆须写 共胆=…点名）',
            })
    return warnings


def _today_ticket_block(content: str) -> str:
    """只取【今日票面】段，避免文首叙述里的 稳=/博= 假阳性（V17.4.91）。"""
    m = re.search(r'【今日票面】[\s\S]*?(?=\n【(?!今日票面)|$)', content)
    return m.group(0) if m else ''


def _ticket_lines(content: str) -> list[str]:
    blk = _today_ticket_block(content) or content
    return [m.group(0) for m in re.finditer(r'(?:稳|博|大博|机动|尖可选)\s*=[^\n]+', blk)]


def _away_match_nums(legs: str) -> set[str]:
    """票腿里押客侧的场次编号（锁客/客胜/让负）。"""
    return set(re.findall(r'(?<!\d)(\d{3})(?!\d)\s*(?:锁客\*?|客胜|让负)', legs))


def _ledger_single(line: str) -> bool:
    """V17.4.87 账本单关：博/大博/机动=≤4元｜…单关…｜SP=≥2.0｜我估≥40%（稳不放行）。"""
    if not re.match(r'(?:博|大博|机动)\s*=', line) or '单关' not in line:
        return False
    stake = re.match(r'(?:博|大博|机动)\s*=\s*(\d+)\s*元', line)
    sp = re.search(r'SP\s*=\s*(\d+(?:\.\d+)?)', line)
    est = re.search(r'我估\s*=?\s*(\d+)\s*%', line)
    return bool(stake and sp and est and int(stake.group(1)) <= 4
                and float(sp.group(1)) >= 2.0 and int(est.group(1)) >= 40)


def lint_edge_hub(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """V17.4.81：① 排主胜须主场=挡得住；② 押客腿最多进1张票；③ 非空仓须账本=过。"""
    warnings = []
    if day and day < EDGE_HUB_DAY:
        return warnings
    for sec in sections:
        blob = '\n'.join(sec['lines'])
        if '【取证清单】' not in blob:
            continue
        if not re.search(r'排除\s*=\s*主胜', blob):
            continue
        pm = re.search(r'【强弱对位】[^\n]*', blob)
        if not pm:
            warnings.append({
                'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': sec['header'],
                'message': '排除=主胜 须写【强弱对位】…｜主场=挡得住|挡不住（V17.4.81）',
            })
            continue
        line = pm.group(0)
        if re.search(r'主场\s*=\s*挡不住', line):
            warnings.append({
                'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': sec['header'],
                'message': '主场=挡不住，禁排主胜；改暂缓或换侧（V17.4.81）',
            })
        elif not re.search(r'主场\s*=\s*挡得住', line):
            warnings.append({
                'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': sec['header'],
                'message': '排除=主胜 须写 主场=挡得住|挡不住（V17.4.81）',
            })
    if not filepath:
        return warnings
    try:
        content = open(filepath, encoding='utf-8').read()
    except OSError:
        return warnings
    ticket_block = content
    tm = re.search(r'【今日票面】([\s\S]*?)(?=\n【|\n## |\Z)', content)
    if tm:
        ticket_block = tm.group(0)
    lines = _ticket_lines(ticket_block)
    empty = bool(re.search(r'方案\s*=\s*空仓|空仓', ticket_block))
    if lines and not empty and not re.search(r'账本\s*=\s*过', ticket_block):
        warnings.append({
            'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': '【今日票面】',
            'message': '非空仓须写 账本=过，并由票面清单核算实际本金',
        })
    if (not day or day >= V18_DAY) and lines and not empty and not re.search(r'EV审计\s*=\s*过', ticket_block):
        warnings.append({
            'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': '【今日票面】',
            'message': 'V18 非空仓须写 EV审计=过，并由 tickets.json 验证整票保守EV>0',
        })
    if not day or day >= V18_DAY:
        return warnings
    away_counts: dict[str, int] = {}
    for line in lines:
        parts = re.split(r'[｜|]', line)
        legs = parts[1] if len(parts) >= 2 else line
        for num in _away_match_nums(legs):
            away_counts[num] = away_counts.get(num, 0) + 1
    for num, n in away_counts.items():
        if n >= 2:
            warnings.append({
                'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': f'{num}押客',
                'message': f'押客腿{num}进了{n}张票，最多1张，禁当共同胆（V17.4.81）',
            })
    single_ok = (lambda l: False) if (day and day < LEDGER_SINGLE_DAY) else _ledger_single
    if not (day and day < PLAY_FREE_DAY):
        for line in lines:
            if re.match(r'(?:稳|博|大博|机动|尖可选)\s*=\s*空', line):
                continue
            parts = re.split(r'[｜|]', line)
            legs = parts[1] if len(parts) >= 2 else line
            nums = set(re.findall(r'(?<!\d)(\d{3})(?!\d)', legs))
            if len(nums) == 1 and not single_ok(line):
                warnings.append({
                    'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': line[:30],
                    'message': '一张票只有1场（单关），最少二串一（V17.4.84）；账本单关须 博/大博/机动=≤4元｜单关｜SP=≥2.0｜我估≥40%（V17.4.87）',
                })
    if not (day and day < DOUBLE_DAY):
        live = [l for l in lines if not re.match(r'(?:稳|博|大博|机动|尖可选)\s*=\s*空', l)]
        nolose = bool(day) and STABLE_NOLOSE_DAY <= day < STABLE_DOUBLE_DAY
        stable_live = [l for l in live if nolose and re.match(r'稳\s*=', l)]
        for line in stable_live:
            if not re.search(r'回本\s*=\s*过', line):
                warnings.append({
                    'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': line[:30],
                    'message': '稳票须写 回本=过（每条命中路返还≥该票本金，不要求翻倍；V17.4.95）',
                })
        if [l for l in live if l not in stable_live] and not empty and not re.search(r'翻倍\s*=\s*过', ticket_block):
            warnings.append({
                'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': '【今日票面】',
                'message': '非空仓须写 翻倍=过（每条命中路返还≥2倍该票本金；V17.4.85；4.95 起稳票改 回本=过）',
            })
        caution = set()
        for sec in sections:
            nm = re.search(r'(\d{3})', sec['header'])
            if nm and re.search(r'动作\s*=\s*CAUTION|弱置信\s*=\s*是', '\n'.join(sec['lines'])):
                caution.add(nm.group(1))
        for line in live:
            if single_ok(line):
                continue
            parts = re.split(r'[｜|]', line)
            legs = parts[1] if len(parts) >= 2 else line
            for leg in re.split(r'[×xX*]', legs):
                lm = re.search(r'(?<!\d)(\d{3})(?!\d)', leg)
                if lm and lm.group(1) in caution and '/' not in leg:
                    warnings.append({
                        'rule': 'lint_edge_hub', 'severity': 'ERROR', 'match': leg.strip()[:20],
                        'message': f'CAUTION场{lm.group(1)}进票须复式罩冷门点名结果（如胜/平；V17.4.85）',
                    })
    return warnings


def lint_market_edge(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """V17.4.83：每个票面候选须【市场漏】隐含=NN%｜我估=NN%｜漏=…（缺行 ERROR）；没边只 WARN 记账，不挡票。"""
    warnings = []
    if (day and day < MARKET_EDGE_DAY) or not filepath:
        return warnings
    try:
        content = open(filepath, encoding='utf-8').read()
    except OSError:
        return warnings
    cand_m = re.search(r'【票面候选】([^\n]*)', content)
    if not cand_m:
        return warnings
    for num in sorted(set(re.findall(r'(?<!\d)(\d{3})(?!\d)', cand_m.group(1)))):
        blob = '\n'.join(
            '\n'.join(s['lines']) for s in sections
            if re.search(rf'(?<!\d){num}(?!\d)', s['header'])
        )
        em = re.search(r'【市场漏】[^\n]*', blob)
        if not em:
            warnings.append({
                'rule': 'lint_market_edge', 'severity': 'ERROR', 'match': f'候选{num}',
                'message': '候选须写【市场漏】押=…｜隐含=NN%｜我估=NN%｜漏=…（V17.4.82）',
            })
            continue
        line = em.group(0)
        imp = re.search(r'隐含\s*=\s*(\d+(?:\.\d+)?)\s*%', line)
        est = re.search(r'我估\s*=\s*(\d+(?:\.\d+)?)\s*%', line)
        gap = re.search(r'漏\s*=\s*([^｜|\n]*)', line)
        if not (imp and est):
            warnings.append({
                'rule': 'lint_market_edge', 'severity': 'ERROR', 'match': f'候选{num}',
                'message': '【市场漏】须有 隐含=NN% 与 我估=NN%（V17.4.82）',
            })
            continue
        gap_txt = gap.group(1).strip() if gap else ''
        if (not gap_txt or re.fullmatch(r'无|缺|·|-', gap_txt)
                or float(est.group(1)) - float(imp.group(1)) < 5):
            warnings.append({
                'rule': 'lint_market_edge', 'severity': 'WARN', 'match': f'候选{num}',
                'message': f'没边（我估{est.group(1)}%/隐含{imp.group(1)}%）只记账，不挡票（V17.4.83）',
            })
    return warnings


PLAY_SP_FIELD = {'胜平负': 'JC_SP=', '让球': 'HHAD_SP=', '总进球': 'TTG_SP=', '比分': 'CRS_SP='}
PLAY_ROUTE_VALUES = set(PLAY_SP_FIELD) | {'观望'}
RESEARCH_PLAY_REQUIRED = ('场次=', '选项=', 'EV=', '标签=')


def _split_plays(text: str) -> list[str]:
    return [t for t in re.split(r'[、,，/+]| \| ', text) if t]


def lint_play_routing(sections: list[dict], day: str | None = None, filepath: str | None = None) -> list[dict]:
    """V18.1：候选须写【玩法路由】与在售玩法 SP 采集状态；【研究玩法】每行须带实际SP/EV/标签且不进票面。"""
    out: list[dict] = []
    if (day and day < PLAY_ROUTE_DAY) or not filepath:
        return out
    try:
        content = open(filepath, encoding='utf-8').read()
    except OSError:
        return out

    def err(match, message, severity='ERROR'):
        out.append({'rule': 'lint_play_routing', 'severity': severity, 'match': match, 'message': message})

    cand_m = re.search(r'【票面候选】([^\n]*)', content)
    candidates = sorted(set(re.findall(r'(?<!\d)(\d{3})(?!\d)', cand_m.group(1).split('剔=', 1)[0]))) if cand_m else []
    for num in candidates:
        blob = '\n'.join(
            '\n'.join(s['lines']) for s in sections
            if re.search(rf'(?<!\d){num}(?!\d)', s['header'])
        )
        if not blob:
            continue
        rm = re.search(r'【玩法路由】([^\n]*)', blob)
        if not rm:
            err(f'候选{num}', '候选须写【玩法路由】路由=胜平负|让球|总进球|比分|观望｜依据=…（V18.1）')
            routed = []
        else:
            line = rm.group(1)
            vm = re.search(r'路由\s*=\s*([^｜|\n]*)', line)
            routed = _split_plays(vm.group(1).strip()) if vm else []
            bad = [t for t in routed if t not in PLAY_ROUTE_VALUES]
            if not routed or bad:
                err(f'候选{num}', f'【玩法路由】路由值非法：{vm.group(1).strip() if vm else "缺"}（须为 胜平负/让球/总进球/比分/观望）')
                routed = [t for t in routed if t in PLAY_ROUTE_VALUES]
            elif '观望' in routed and len(routed) > 1:
                err(f'候选{num}', '路由=观望 不能与其他玩法并列；要么观望，要么点名价格线')
            if not re.search(r'依据\s*=\s*[^｜|\n]*[^\s｜|]', line):
                err(f'候选{num}', '【玩法路由】须写 依据=（结果清晰度/净胜清晰度/总λ稳定度）', 'WARN')
        for play in dict.fromkeys(routed):
            field = PLAY_SP_FIELD.get(play)
            if not field:
                continue
            fm = re.search(rf'{field}([^\n]*)', blob)
            if not fm:
                err(f'候选{num}', f'路由到{play}但缺 {field}…；未开售也要写 {field}未开售')
            elif '未开售' in fm.group(1):
                err(f'候选{num}', f'路由到{play}而 {field}未开售；改路由或写观望', 'WARN')
        sale = re.search(r'在售\s*=\s*([^｜|\n]*)', blob)
        if not sale:
            err(f'候选{num}', '缺 在售=…｜已采=…｜缺=…＋原因；未采齐在售玩法SP不得宣布“无可买”', 'WARN')
        else:
            for play in dict.fromkeys(_split_plays(sale.group(1).strip())):
                field = PLAY_SP_FIELD.get(play)
                if field and not re.search(rf'{field}', blob):
                    err(f'候选{num}', f'在售含{play}但缺 {field}…（含采集时间；未开售写 未开售）')

    in_ticket = False
    for raw in content.splitlines():
        line = raw.strip()
        if '【今日票面】' in line:
            in_ticket = True
        if not line.startswith('研究玩法='):
            continue
        if in_ticket:
            err('【今日票面】', '【研究玩法】不得写进票面块；实际出票须进 tickets.json 审计')
            continue
        body = line.split('=', 1)[1]
        if re.fullmatch(r'\s*无\s*', body):
            continue
        missing = [f for f in RESEARCH_PLAY_REQUIRED if f not in line]
        if missing:
            err('研究玩法', f'研究玩法行缺 {"/".join(missing)}（须带场次/选项/EV/标签）')
            continue
        num_m = re.search(r'场次\s*=\s*(\d{3})', line)
        if not num_m:
            err('研究玩法', '研究玩法行 场次= 须为三位编号')
        elif candidates and num_m.group(1) not in candidates:
            err('研究玩法', f'研究玩法场次 {num_m.group(1)} 不在【票面候选】内')
        if not re.search(r'标签\s*=\s*(?:非正EV|正EV)', line):
            err('研究玩法', '研究玩法行须写 标签=非正EV|正EV（研究层不是投注建议）')
        opt = re.search(r'选项\s*=\s*([^｜|\n]*)', line)
        opt_txt = opt.group(1).strip() if opt else ''
        ev_m = re.search(r'(?<!保守)EV\s*=\s*(-?\d+(?:\.\d+)?)\s*%', line)
        if re.search(r'[+/、]', opt_txt):
            if not re.search(r'档数\s*=\s*\d+', line):
                err('研究玩法', f'复式“{opt_txt}”须写 档数=')
            if not re.search(r'本金\s*=\s*\d+(?:\.\d+)?\s*元', line):
                err('研究玩法', f'复式“{opt_txt}”须写 本金=（2元×档数×倍数）')
            if not ev_m:
                err('研究玩法', f'复式“{opt_txt}”须写 EV=Σ(p_i×SP_i)/档数-1')
            continue
        sp_m = re.search(r'实际SP\s*=\s*(\d+(?:\.\d+)?)', line)
        p_m = re.search(r'p_model\s*=\s*(\d+(?:\.\d+)?)\s*%', line)
        if not sp_m:
            err('研究玩法', f'“{opt_txt}”须写 实际SP=（无价不成立）')
        if not p_m:
            err('研究玩法', f'“{opt_txt}”须写 p_model=NN%')
        if not ev_m:
            err('研究玩法', f'“{opt_txt}”须写 EV=NN%')
        if sp_m and p_m and ev_m:
            calc = float(p_m.group(1)) / 100 * float(sp_m.group(1)) - 1
            if abs(calc * 100 - float(ev_m.group(1))) > 1.5:
                err('研究玩法',
                    f'EV 与 p×SP-1 不符：写 {ev_m.group(1)}%，算得 {calc * 100:.1f}%'
                    f'（p={p_m.group(1)}%/SP={sp_m.group(1)}）')
    return out


_NUM = r'\d+(?:\.\d+)?'
LAMBDA_H_RE = re.compile(rf'λ_H\s*=\s*({_NUM})')
LAMBDA_A_RE = re.compile(rf'λ_A\s*=\s*({_NUM})')
LAMBDA_INTERVAL_RE = re.compile(
    rf'λ区间\s*=\s*H\s*\[\s*({_NUM})\s*[,，]\s*({_NUM})\s*\]\s*/\s*A\s*\[\s*({_NUM})\s*[,，]\s*({_NUM})\s*\]'
)
TRIPLE_PCT_RE = rf'({_NUM})\s*%\s*/\s*({_NUM})\s*%\s*/\s*({_NUM})\s*%'
P_MODEL_RE = re.compile(rf'p_model_H/D/A\s*=\s*{TRIPLE_PCT_RE}')
CONSERVATIVE_P_RE = re.compile(rf'保守P\s*=\s*{TRIPLE_PCT_RE}')
OUTCOME_LABELS = ('主胜', '平', '客胜')
CONSERVATIVE_TOLERANCE = 0.005  # 保守P 与角点法重算的容差：0.5pp
P_MODEL_TOLERANCE = 0.01  # p_model 与 λ 重算的容差：1pp（λ 只写到两位小数）


def lint_conservative_probability(sections: list[dict], day: str | None = None,
                                  filepath: str | None = None) -> list[dict]:
    """V18.1：候选须写 λ区间+区间依据；保守P 须由角点法脚本导出，lint 重算比对，禁手填。"""
    out: list[dict] = []
    if (day and day < CONSERVATIVE_DAY) or not filepath:
        return out
    try:
        content = open(filepath, encoding='utf-8').read()
    except OSError:
        return out

    def err(match, message, severity='ERROR'):
        out.append({'rule': 'lint_conservative_probability', 'severity': severity,
                    'match': match, 'message': message})

    cand_m = re.search(r'【票面候选】([^\n]*)', content)
    candidates = sorted(set(re.findall(r'(?<!\d)(\d{3})(?!\d)',
                                       cand_m.group(1).split('剔=', 1)[0]))) if cand_m else []
    # 研究二串一（V17.4.109+）不以保守EV>0为闸；本 lint 仍用于旧 V18 tickets.json 路径。
    # 进了票的场次不许用 null 绕过；未进票的候选允许「未估」
    ticketed: set[str] = set()
    for line in _ticket_lines(content):
        if not re.search(r'=\s*空', line):
            ticketed.update(re.findall(r'(?<!\d)(\d{3})(?!\d)', line.split('弃因=', 1)[0]))
    for num in candidates:
        blob = '\n'.join(
            '\n'.join(s['lines']) for s in sections
            if re.search(rf'(?<!\d){num}(?!\d)', s['header'])
        )
        if not blob:
            continue
        tag = f'候选{num}'

        # p_model 与 保守P 只在【统一概率】那一行取，避免误读【市场与EV】的单选项 保守P=
        pm_line_m = re.search(r'^[^\n]*p_model_H/D/A\s*=[^\n]*$', blob, re.M)
        pm_line = pm_line_m.group(0) if pm_line_m else ''
        pm_m = P_MODEL_RE.search(pm_line)
        if not pm_m:
            if CONSERVATIVE_P_RE.search(pm_line):
                err(tag, 'p_model_H/D/A 缺失或为 null 时不得给 保守P 数值；未估就整行写 null')
            elif num in ticketed:
                err(tag, '已进票却缺 p_model_H/D/A=三个百分数；保守EV 是唯一出票闸，'
                         'null 无法审计，须先估 λ 再用角点法导出保守P')
            continue
        p_model = tuple(float(g) / 100 for g in pm_m.groups())

        lam_h_m, lam_a_m = LAMBDA_H_RE.search(blob), LAMBDA_A_RE.search(blob)
        if not lam_h_m or not lam_a_m:
            err(tag, '有 p_model 但缺 λ_H= 或 λ_A=；概率须可追溯到 λ，不得直接写结论')
            continue
        lam_h, lam_a = float(lam_h_m.group(1)), float(lam_a_m.group(1))

        if not re.search(r'λ区间\s*=', blob):
            err(tag, '缺 λ区间=H[lo,hi]/A[lo,hi]；保守P 由角点法导出，无区间无法重算')
            interval = None
        else:
            iv_m = LAMBDA_INTERVAL_RE.search(blob)
            if not iv_m:
                err(tag, 'λ区间= 须写成 H[lo,hi]/A[lo,hi] 四个数')
                interval = None
            else:
                interval = tuple(float(g) for g in iv_m.groups())
                h_lo, h_hi, a_lo, a_hi = interval
                if not (h_lo < h_hi and a_lo < a_hi):
                    err(tag, f'λ区间上下界写反或相等：H[{h_lo},{h_hi}]/A[{a_lo},{a_hi}]')
                    interval = None
                elif not (h_lo <= lam_h <= h_hi and a_lo <= lam_a <= a_hi):
                    err(tag, f'λ 点估计须落在区间内：λ_H={lam_h} vs H[{h_lo},{h_hi}]，'
                             f'λ_A={lam_a} vs A[{a_lo},{a_hi}]')
                    interval = None
        if interval and not re.search(r'区间依据\s*=\s*[^｜|\n]*[^\s｜|]', blob):
            err(tag, '缺 区间依据=（样本n+口径+阵容）；λ区间直接决定能否出票，不得为过闸收窄')

        if not re.search(r'保守P\s*=', pm_line):
            err(tag, '缺 保守P=主/平/客；须用 scripts/conservative_probability.py 角点法导出，禁手填')
            continue
        cons_m = CONSERVATIVE_P_RE.search(pm_line)
        if not cons_m:
            err(tag, '保守P= 须写成三个百分数，如 39.3%/22.2%/16.9%')
            continue
        cons = tuple(float(g) / 100 for g in cons_m.groups())

        for label, c, p in zip(OUTCOME_LABELS, cons, p_model):
            if c > p + 1e-9:
                err(tag, f'保守P({label})={c * 100:.1f}% 高于 p_model={p * 100:.1f}%；保守不得比点估计乐观')

        if not interval:
            continue
        try:
            expected = conservative_model(lam_h, lam_a, *interval)['result']
        except ValueError as exc:
            err(tag, f'角点法重算失败：{exc}')
            continue
        for label, wrote, want in zip(OUTCOME_LABELS, cons, expected):
            if abs(wrote - want) > CONSERVATIVE_TOLERANCE:
                err(tag, f'保守P({label}) 写 {wrote * 100:.1f}%，角点法算得 {want * 100:.1f}%'
                         f'（容差 {CONSERVATIVE_TOLERANCE * 100:.1f}pp）；须照抄脚本输出，禁手填')
        point = result_probabilities(score_matrix(lam_h, lam_a))
        for label, wrote, want in zip(OUTCOME_LABELS, p_model, point):
            if abs(wrote - want) > P_MODEL_TOLERANCE:
                err(tag, f'p_model({label}) 写 {wrote * 100:.1f}%，由 λ_H={lam_h}/λ_A={lam_a} '
                         f'算得 {want * 100:.1f}%；概率须与 λ 同源', 'WARN')
    return out


def run_lint(filepath: str, day: str | None = None) -> dict:
    """运行全部 lint 规则，返回报告。"""
    if day is None:
        m = re.search(r'\d{4}-\d{2}-\d{2}', filepath)
        day = m.group(0) if m else datetime.now().strftime('%Y-%m-%d')
    sections = parse_sections(filepath)
    print(f"稿日: {day}｜解析到 {len(sections)} 场比赛段")
    print(f"日闸: STRUCTURE_GATE={STRUCTURE_GATE_DAY}, DIR_MUST={DIR_MUST_DAY}, LEAN={LEAN_DAY}, EXCLUDE={EXCLUDE_DAY}, EXCLUDE_INTEL={EXCLUDE_INTEL_DAY}, SEASONING={SEASONING_DAY}, EURO_DEEP={EURO_DEEP_AWAY_DAY}, DUAL_DEBUT={DUAL_DEBUT_DAY}, SUMMARY={SUMMARY_TABLE_DAY}, SUMMARY_HC={SUMMARY_HC_COL_DAY}, HC_ONLY={HC_ONLY_DAY}, COLD_UPSET={COLD_UPSET_DAY}, HC_SPF_SINGLE={HC_SPF_SINGLE_DAY}, DEEP_LOCK={DEEP_LOCK_DAY}, TICKET={TICKET_DAY}, TICKET16={TICKET16_DAY}, TICKET_CROSS={TICKET_CROSS_DAY}, TICKET_STABLE={TICKET_STABLE_DAY}, HUB_PAIR={HUB_PAIR_DAY}, EDGE_HUB={EDGE_HUB_DAY}, MARKET_EDGE={MARKET_EDGE_DAY}, PLAY_FREE={PLAY_FREE_DAY}, DOUBLE={DOUBLE_DAY}, STYLE_FETCH={STYLE_FETCH_DAY}, SCORE_PACK={SCORE_PACK_DAY}, CANDIDATE={CANDIDATE_FIRST_DAY}, PROCESS={PROCESS_FILE_DAY}, LINEUP={LINEUP_GATE_DAY}, DELIVERY={DELIVERY_DAY}, FLOW_FIX={FLOW_FIX_DAY}, JUDGE_FIX={JUDGE_FIX_DAY}, QUALITY={QUALITY_LAYER_DAY}, ACCURACY={ACCURACY_DAY}, MUST_GATHER={MUST_GATHER_DAY}, FETCH_CHANNEL={FETCH_CHANNEL_DAY}, PLAY_ROUTE={PLAY_ROUTE_DAY}, CONSERVATIVE={CONSERVATIVE_DAY}, MIRROR={MIRROR_DIRECTION_DAY}, MASSACRE={MASSACRE_BRACKET_DAY}, ARGMAX={MODEL_ARGMAX_DAY}")
    print("-" * 60)

    all_warnings = []
    if not sections:
        all_warnings.append({
            'rule': 'lint_parse_sections',
            'severity': 'ERROR',
            'match': filepath,
            'message': '解析到 0 场（标题须含 vs/VS 或 周[一二三四五六日]001；0场全绿=FAIL）',
        })
        print(f"\n[lint_parse_sections] 发现 1 个问题:")
        print(f"  [ERROR] {filepath[:50]:50s} {all_warnings[0]['message']}")
    else:
        rules = [
            ("lint_low_structure_weld", lint_low_structure_weld),
            ("lint_02_atom_text", lint_02_atom_text),
            ("lint_lean_pack", lint_lean_pack),
            ("lint_exclude_three_step", lint_exclude_three_step),
            ("lint_exclude_intel_gate", lint_exclude_intel_gate),
            ("lint_fake_heat_cold_exclude", lint_fake_heat_cold_exclude),
            ("lint_seasoning_pack", lint_seasoning_pack),
            ("lint_deep_lock_receipt", lint_deep_lock_receipt),
            ("lint_euro_deep_away", lint_euro_deep_away),
            ("lint_dual_debut_lock", lint_dual_debut_lock),
            ("lint_handicap_only_channel", lint_handicap_only_channel),
            ("lint_cold_upset_banner", lint_cold_upset_banner),
            ("lint_direction_score_consistency", lint_direction_score_consistency),
            ("lint_score_pack", lint_score_pack),
            ("lint_deep_away_trap", lint_deep_away_trap),
            ("lint_form_gate", lint_form_gate),
            ("lint_both_score", lint_both_score),
            ("lint_state_crush", lint_state_crush),
            ("lint_market_divergence", lint_market_divergence),
            ("lint_mirror_direction", lint_mirror_direction),
            ("lint_massacre_bracket", lint_massacre_bracket),
            ("lint_direction_vs_model", lint_direction_vs_model),
        ]

        for name, fn in rules:
            w = fn(sections, day)
            all_warnings.extend(w)
            if w:
                print(f"\n[{name}] 发现 {len(w)} 个问题:")
                for item in w:
                    print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
            else:
                print(f"\n[{name}] ✓ 通过")

        # 方向原子须读交卷模式
        w_dir = lint_02_must_direction(sections, day, filepath=filepath)
        all_warnings.extend(w_dir)
        if w_dir:
            print(f"\n[lint_02_must_direction] 发现 {len(w_dir)} 个问题:")
            for item in w_dir:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_02_must_direction] ✓ 通过")

        w_thin = lint_thin_intel_score(sections, day, filepath=filepath)
        all_warnings.extend(w_thin)
        if w_thin:
            print(f"\n[lint_thin_intel_score] 发现 {len(w_thin)} 个问题:")
            for item in w_thin:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_thin_intel_score] ✓ 通过")

        # 汇总表需读全文（表在场次段外）
        w_sum = lint_summary_table(sections, day, filepath=filepath)
        all_warnings.extend(w_sum)
        if w_sum:
            print(f"\n[lint_summary_table] 发现 {len(w_sum)} 个问题:")
            for item in w_sum:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_summary_table] ✓ 通过")

        w_hc_single = lint_hc_spf_single(sections, day, filepath=filepath)
        all_warnings.extend(w_hc_single)
        if w_hc_single:
            print(f"\n[lint_hc_spf_single] 发现 {len(w_hc_single)} 个问题:")
            for item in w_hc_single:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_hc_spf_single] ✓ 通过")

        w_ticket = lint_today_ticket(sections, day, filepath=filepath)
        all_warnings.extend(w_ticket)
        if w_ticket:
            print(f"\n[lint_today_ticket] 发现 {len(w_ticket)} 个问题:")
            for item in w_ticket:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_today_ticket] ✓ 通过")

        w_delivery = lint_delivery_pack(sections, day, filepath=filepath)
        all_warnings.extend(w_delivery)
        if w_delivery:
            print(f"\n[lint_delivery_pack] 发现 {len(w_delivery)} 个问题:")
            for item in w_delivery:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_delivery_pack] ✓ 通过")

        w_ql = lint_quality_layer(sections, day)
        all_warnings.extend(w_ql)
        if w_ql:
            print(f"\n[lint_quality_layer] 发现 {len(w_ql)} 个问题:")
            for item in w_ql:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_quality_layer] ✓ 通过")


        w_cup = lint_cup_unveiling_accuracy(sections, day)
        all_warnings.extend(w_cup)
        if w_cup:
            print(f"\n[lint_cup_unveiling_accuracy] 发现 {len(w_cup)} 个问题:")
            for item in w_cup:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_cup_unveiling_accuracy] ✓ 通过")

        w_mg = lint_must_gather_triple(sections, day)
        all_warnings.extend(w_mg)
        if w_mg:
            print(f"\n[lint_must_gather_triple] 发现 {len(w_mg)} 个问题:")
            for item in w_mg:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_must_gather_triple] ✓ 通过")

        w_fc = lint_fetch_channel(sections, day)
        all_warnings.extend(w_fc)
        if w_fc:
            print(f"\n[lint_fetch_channel] 发现 {len(w_fc)} 个问题:")
            for item in w_fc:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_fetch_channel] ✓ 通过")

        w_proc = lint_process_sidecar(sections, day, filepath=filepath)
        all_warnings.extend(w_proc)
        if w_proc:
            print(f"\n[lint_process_sidecar] 发现 {len(w_proc)} 个问题:")
            for item in w_proc:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_process_sidecar] ✓ 通过")

        w_hub = lint_hub_pairing(sections, day, filepath=filepath)
        all_warnings.extend(w_hub)
        if w_hub:
            print(f"\n[lint_hub_pairing] 发现 {len(w_hub)} 个问题:")
            for item in w_hub:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_hub_pairing] ✓ 通过")

        w_edge = lint_edge_hub(sections, day, filepath=filepath)
        all_warnings.extend(w_edge)
        if w_edge:
            print(f"\n[lint_edge_hub] 发现 {len(w_edge)} 个问题:")
            for item in w_edge:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_edge_hub] ✓ 通过")

        w_mkt = lint_market_edge(sections, day, filepath=filepath)
        all_warnings.extend(w_mkt)
        if w_mkt:
            print(f"\n[lint_market_edge] 发现 {len(w_mkt)} 个问题:")
            for item in w_mkt:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_market_edge] ✓ 通过")

        w_route = lint_play_routing(sections, day, filepath=filepath)
        all_warnings.extend(w_route)
        if w_route:
            print(f"\n[lint_play_routing] 发现 {len(w_route)} 个问题:")
            for item in w_route:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_play_routing] ✓ 通过")

        w_cons = lint_conservative_probability(sections, day, filepath=filepath)
        all_warnings.extend(w_cons)
        if w_cons:
            print(f"\n[lint_conservative_probability] 发现 {len(w_cons)} 个问题:")
            for item in w_cons:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print(f"\n[lint_conservative_probability] ✓ 通过")

        w_exec = lint_execution(sections, day, filepath)
        all_warnings.extend(w_exec)
        if w_exec:
            print(f"\n[lint_execution] 发现 {len(w_exec)} 个问题:")
            for item in w_exec:
                print(f"  [{item['severity']}] {item['match'][:50]:50s} {item['message']}")
        else:
            print("\n[lint_execution] ✓ 通过")

    print("\n" + "=" * 60)
    total = len(all_warnings)
    errors = sum(1 for w in all_warnings if w['severity'] == 'ERROR')
    warns = sum(1 for w in all_warnings if w['severity'] == 'WARN')
    print(f"总计: {total} 个问题 (ERROR={errors}, WARN={warns})")

    return {
        'total': total,
        'errors': errors,
        'warnings': warns,
        'items': all_warnings,
    }



def lint_deep_away_trap(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    深盘陷阱检测（V17.4.29 扩展）。
    触发条件（满足任一）但无确认书/未降级 → warn：
    1. 客队豪门 + SP_A <= 1.50
    2. 客队豪门 + 亚盘客让 >= 0.75
    3. 跨市场背离（竞彩让球盘与亚盘初盘 >= 1 档）
    """
    TRAP_DAY = "2026-09-07"
    if not day or day >= V18_DAY:
        return []
    if day and day < TRAP_DAY:
        return []

    # 导入豪门检测
    import importlib.util
    import os
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("deep_away_trap", os.path.join(_SCRIPT_DIR, "deep_away_trap.py"))
    trap_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trap_module)
    is_big_club = trap_module.is_big_club
    DEEP_AWAY_THRESHOLD = trap_module.DEEP_AWAY_THRESHOLD
    ASIAN_HANDICAP_THRESHOLD = trap_module.ASIAN_HANDICAP_THRESHOLD

    warnings = []
    for sec in sections:
        lines = sec['lines']
        header = sec['header']
        body = sec.get('body', '')

        # 提取客队（从标题 "主队 vs 客队"；兼容 VS）
        away = None
        parts = VS_SPLIT_RE.split(header)
        if len(parts) >= 2:
            away = parts[1].strip().split('｜')[0].strip()

        if not away or not is_big_club(away):
            continue

        # 检测触发条件
        triggered = False
        trigger_reason = ""

        # 条件1: SP_A <= 1.50
        sp = None
        for line in lines:
            sp = parse_sp_line(line)
            if sp:
                break
        if sp:
            sp_h, sp_d, sp_a = sp
            if sp_a <= DEEP_AWAY_THRESHOLD:
                triggered = True
                trigger_reason = f"SP_A={sp_a:.2f}"

        # 条件2: 亚盘客让 >= 0.75
        if not triggered:
            ah_match = re.search(r'客让\s*([+-]?\d+\.?\d*)', body)
            if ah_match:
                ah = float(ah_match.group(1))
                if abs(ah) >= ASIAN_HANDICAP_THRESHOLD:
                    triggered = True
                    trigger_reason = f"亚盘客让={ah}"

        # 条件3: 跨市场背离
        if not triggered:
            if '跨市场背离' in body or '竞彩让' in body and '亚盘' in body:
                div_match = re.search(r'竞彩让\s*([+-]?\d+\.?\d*).*?亚盘.*?([+-]?\d+\.?\d*)', body)
                if div_match:
                    jc_handicap = float(div_match.group(1))
                    ah_handicap = float(div_match.group(2))
                    if abs(jc_handicap - ah_handicap) >= 1:
                        triggered = True
                        trigger_reason = f"跨市场背离:竞彩{jc_handicap}vs亚盘{ah_handicap}"

        if not triggered:
            continue

        # 检查是否有确认书或降级
        has_trap = False
        has_downgrade = False
        for line in lines:
            if '深盘陷阱' in line or '确认书' in line:
                has_trap = True
            if 'dirty' in line.lower() or '降级' in line or '不进TOP2' in line:
                has_downgrade = True

        if has_trap and has_downgrade:
            continue

        warnings.append({
            'rule': 'lint_deep_away_trap',
            'severity': 'WARN',
            'match': header,
            'away': away,
            'message': f"深盘豪门客场未做确认书/未降级: {away} ({trigger_reason})"
        })

    return warnings



def lint_ics_check(sections: list[dict], day: str | None = None) -> list[dict]:
    """P3: ICS / 情报档检查。V17.4.51：认情报档=；观察骨架免强制。"""
    if day and day < ICS_MIN_DAY:
        return []
    deep_mark = re.compile(r'###?\s*取证清单|【取证清单】')
    warnings: list[dict] = []
    for sec in sections:
        body = sec.get("body", "") or '\n'.join(sec.get('lines', []))
        if day and day >= FLOW_FIX_DAY and not deep_mark.search(body):
            continue
        has_ics = (
            "ICS" in body
            or "情报质量评分" in body
            or "情报档=" in body
            or "情报档＝" in body
        )
        if not has_ics:
            warnings.append({
                "rule": "lint_ics_missing",
                "severity": "WARN",
                "match": sec.get("header", "")[:40],
                "message": "认真拆未写 情报档=/ICS → 须补 (V17.4.51)",
            })
    return warnings


def lint_red_flags(sections: list[dict], day: str | None = None) -> list[dict]:
    """P3: 红旗清单扫描。"""
    if day and day < RED_FLAG_DAY:
        return []
    import re
    red_patterns = [
        ("RF_01", r"几乎不丢球|不丢球|零封.*稳|防线固若金汤"),
        ("RF_02", r"复仇.*必胜|讨债.*稳赢|主场.*必胜"),
        ("RF_03", r"赛程.*完全.*不利|一定.*疲劳"),
        ("RF_04", r"客队.*不可能|主队.*绝对|不可能.*输"),
        ("RF_05", r"正常.*发挥.*就赢|正常打.*就赢"),
        ("RF_06", r"虽然.*但是.*强|虽然.*不过.*必胜"),
    ]
    warnings: list[dict] = []
    for sec in sections:
        body = sec.get("body", "")
        for code, pat in red_patterns:
            if re.search(pat, body, re.IGNORECASE):
                warnings.append({
                    "rule": code,
                    "severity": "WARN",
                    "match": sec.get("header", "")[:40],
                    "message": f"红旗信号触发: {code} → 重写 (V17.4.24)",
                })
                break  # 一个section只报一次
    return warnings


def lint_form_gate(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    状态评分硬闸检测（V17.4.28）。
    若 why_reject 含球星名气叙事但未附 [状态评分硬闸] 收据 → ERROR。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < FORM_GATE_DAY:
        return []
    warnings: list[dict] = []
    star_keywords = ["C罗", "梅西", "内马尔", "姆巴佩", "哈兰德", "贝林厄姆", "萨拉赫", "凯恩",
                     "球星", "头牌", "当家", "核心球员", "大腿"]
    for sec in sections:
        body = sec.get("body", "")
        # 检查是否有反剧本收据
        if "【反剧本收据】" not in body:
            continue
        # 提取 why_reject 字段内容
        why_match = re.search(r'why_reject\s*=\s*(.+?)(?:\nclause_id|\n\[|【|$)', body, re.DOTALL)
        why_text = why_match.group(1).strip() if why_match else ""
        # 检查是否以球星名气为核心
        has_star_narrative = any(kw in why_text for kw in star_keywords)
        has_form_gate = "[状态评分硬闸]" in body or "状态评分硬闸" in body
        if has_star_narrative and not has_form_gate:
            warnings.append({
                "rule": "lint_form_gate",
                "severity": "ERROR",
                "match": sec.get("header", "")[:40],
                "message": "why_reject 以球星名气为核心论据但未附 [状态评分硬闸] → 须补近5场评分收据 (V17.4.28)",
            })
    return warnings


def lint_both_score(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    BOTH_SCORE 比分补偿检测（V17.4.28）。
    若触发 BOTH_SCORE 信号，防格必须含 1-1/2-1/1-2 族。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < BOTH_SCORE_DAY:
        return []
    both_score_patterns = [
        r"BOTH_SCORE.*触发",
        r"双方进球",
        r"双方.*均进球≥1",
    ]
    both_score_scores = {"1-1", "2-1", "1-2", "2-2", "3-1", "1-3"}
    warnings: list[dict] = []
    for sec in sections:
        body = sec.get("body", "")
        # 检查是否触发 BOTH_SCORE
        triggered = any(re.search(p, body) for p in both_score_patterns)
        if not triggered:
            continue
        # 提取比分推荐段
        score_section = re.search(r'【比分推荐.*?】(.+?)(?=【|$)', body, re.DOTALL)
        if not score_section:
            continue
        score_text = score_section.group(1)
        # 找主/次/防
        m = re.search(r'主/次/防\s*=\s*([^/\n]+)/([^/\n]+)/([^\n]+)', score_text)
        if not m:
            continue
        defense = m.group(3).strip()
        # 检查防格是否含双方进球比分
        has_both = any(s in defense for s in both_score_scores)
        if not has_both:
            warnings.append({
                "rule": "lint_both_score",
                "severity": "ERROR",
                "match": sec.get("header", "")[:40],
                "message": f"BOTH_SCORE 触发但防格 '{defense}' 不含双方进球比分 (1-1/2-1/1-2 族) → 须补 (V17.4.28)",
            })
    return warnings


def lint_state_crush(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    状态碾压冷门预警检测（V17.4.30）。
    豪门/热门方亚盘让≥0.75 + 核心球员评分<7.0 → WARN。
    """
    if not day or day >= V18_DAY:
        return []
    if day and day < STATE_CRUSH_DAY:
        return []
    warnings: list[dict] = []
    star_keywords = ["C罗", "梅西", "内马尔", "姆巴佩", "哈兰德", "贝林厄姆", "萨拉赫", "凯恩",
                     "球星", "头牌", "当家", "核心球员", "大腿"]
    for sec in sections:
        body = sec.get("body", "")
        header = sec.get("header", "")[:40]

        # 1. 亚盘让≥0.75
        has_deep_handicap = False
        ah_match = re.search(r'(主|客)让\s*([+-]?\d+\.?\d*)', body)
        if ah_match:
            handicap = float(ah_match.group(2))
            if abs(handicap) >= 0.75:
                has_deep_handicap = True

        # 2. 核心球员评分<7.0 或状态下滑
        has_low_form = re.search(r'状态下滑|均分\s*[0-6]\.\d|评分\s*[0-6]\.\d', body)

        # 3. 有豪门/热门叙事
        has_star = any(kw in body for kw in star_keywords)

        if has_deep_handicap and has_low_form and has_star:
            has_state_crush_ack = "状态碾压" in body or ("状态下滑" in body and "降" in body)
            if not has_state_crush_ack:
                warnings.append({
                    "rule": "lint_state_crush",
                    "severity": "WARN",
                    "match": header,
                    "message": "豪门/热门方深让但核心状态下滑 → 须写状态碾压预警回应，方向不得锁热门 (V17.4.30)",
                })

    return warnings


def lint_market_divergence(sections: list[dict], day: str | None = None) -> list[dict]:
    """
    跨市场背离预警检测（V17.4.30）。
    竞彩让球盘与亚盘初盘 ≥1 档背离但未写分歧说明 → WARN。
    """
    if day and day < MARKET_DIV_DAY:
        return []
    warnings: list[dict] = []
    for sec in sections:
        body = sec.get("body", "")
        header = sec.get("header", "")[:40]

        has_divergence = "跨市场背离" in body or ("竞彩让" in body and "亚盘" in body)
        if not has_divergence:
            continue

        has_explanation = "市场分歧说明" in body or "机构分歧" in body or "竞彩深让但亚盘" in body
        if not has_explanation:
            warnings.append({
                "rule": "lint_market_divergence",
                "severity": "WARN",
                "match": header,
                "message": "跨市场背离触发但未写【市场分歧说明】→ 须补 (V17.4.30)",
            })

    return warnings


def _self_check() -> None:
    assert is_match_header('第一场 · 周四004 贝蒂斯 VS 赫塔费')
    assert is_match_header('周五001 京都 vs 柏太阳神')
    assert is_match_header('周一003 主 vs 客')
    assert not is_match_header('精选场次')
    assert not is_match_header('今晚研究 TOP')
    # V17.4.40 深让可锁收据
    bad = [{
        'header': '周日001 中国女 vs 对手',
        'lines': [
            '深让警示触线',
            '方向=锁主',
            '二次=倾斜主胜 → 锁主｜单子腿=主胜',
        ],
    }]
    w_bad = lint_deep_lock_receipt(bad, day='2026-09-22')
    assert len(w_bad) == 1 and w_bad[0]['rule'] == 'lint_deep_lock_receipt'
    good = [{
        'header': '周日001 中国女 vs 对手',
        'lines': [
            '深让警示触线',
            '方向=锁主',
            '【深让可锁】触发=是｜初盘=真开盘｜水位=稳｜现盘=主-2｜依据=盘口｜档差够',
            '二次=倾斜主胜 → 锁主｜单子腿=主胜',
        ],
    }]
    assert lint_deep_lock_receipt(good, day='2026-09-22') == []
    jc_ok = [{
        'header': '周日003 深让场 vs 客',
        'lines': [
            '深让警示触线',
            '方向=锁主',
            '【深让可锁】触发=是｜初盘=竞彩现盘｜现盘=主-2｜水位=竞彩现盘对照｜依据=现盘结构｜档差够',
            '二次=倾斜主胜 → 锁主｜单子腿=主胜',
        ],
    }]
    assert lint_deep_lock_receipt(jc_ok, day='2026-09-22') == []
    soft = [{
        'header': '周日002 贴脸场 vs 客',
        'lines': [
            '深让警示触线',
            '方向=主不败',
            '【深让降维】触发=是｜理由=水位撤热',
        ],
    }]
    assert lint_deep_lock_receipt(soft, day='2026-09-22') == []
    # 观察骨架免冷门预防
    skel = [{
        'header': '周二099 骨架 vs 客',
        'lines': ['排除=客胜｜理由=火力｜质疑=无', '方向=主不败'],
    }]
    assert lint_cold_upset_banner(skel, day='2026-09-22') == []
    # V17.4.52 假热闸 / 弱方向 / 薄比分
    import tempfile
    fake_bad = [{
        'header': '周二010 韩 vs 沙',
        'lines': [
            '排除=客胜｜理由=主场气势｜质疑=主热假热',
            '方向=主不败',
        ],
    }]
    assert any('假热' in x['message'] for x in lint_fake_heat_cold_exclude(fake_bad, day='2026-09-22'))
    fake_ok = [{
        'header': '周二010 韩 vs 沙',
        'lines': [
            '排除=客胜｜理由=客队连败火力｜质疑=主热假热',
            '方向=主不败',
        ],
    }]
    assert lint_fake_heat_cold_exclude(fake_ok, day='2026-09-22') == []
    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8') as tf:
        tf.write('# 测\n交卷模式=研究板\n\n## 周二011 A vs B\n方向=观望\n进球=1-2\n')
        soft_path = tf.name
    try:
        soft_secs = [{'header': '周二011 A vs B', 'lines': ['方向=观望', '进球=1-2']}]
        assert lint_02_must_direction(soft_secs, day='2026-09-22', filepath=soft_path) == []
        with open(soft_path, 'w', encoding='utf-8') as f:
            f.write('# 测\n交卷模式=下注单\n\n## 周二011 A vs B\n方向=观望\n')
        assert any(
            '下注单' in x['message']
            for x in lint_02_must_direction(soft_secs, day='2026-09-22', filepath=soft_path)
        )
    finally:
        os.unlink(soft_path)
    thin_bad = [{
        'header': '周二012 薄 vs 客',
        'lines': [
            '伤停=未见',
            '情报档=偏薄｜CAUTION',
            '方向=主不败',
            '主/次/防=1-0/1-1/0-0',
        ],
    }]
    assert any('弱置信' in x['message'] for x in lint_thin_intel_score(thin_bad, day='2026-09-22'))
    thin_ok = [{
        'header': '周二012 薄 vs 客',
        'lines': [
            '伤停=未见',
            '情报档=偏薄｜CAUTION',
            '方向=主不败｜弱置信=是',
            '比分弃权',
            '进球=1-2',
        ],
    }]
    assert lint_thin_intel_score(thin_ok, day='2026-09-22') == []
    # V17.4.53 主菜质量层
    ql_bad = [{
        'header': '周二002 米尔顿vs克劳利｜英锦标赛',
        'lines': [
            '【取证清单】',
            '伤停=未见',
            '方向=锁主',
            '星级=★★★★☆',
        ],
    }]
    assert any('主菜质量层' in x['message'] for x in lint_quality_layer(ql_bad, day='2026-09-23'))
    ql_cup_bare = [{
        'header': '周二002 米尔顿vs克劳利｜英锦标赛',
        'lines': [
            '【取证清单】',
            '【主菜质量层】',
            '机会质量=缺',
            '风格对位=缺',
            '赛程·轮换=缺',
            '比赛状态=缺',
            '方向=主不败｜弱置信=是',
        ],
    }]
    assert any('轮换' in x['message'] for x in lint_quality_layer(ql_cup_bare, day='2026-09-23'))
    ql_ok = [{
        'header': '周二002 米尔顿vs克劳利｜英锦标赛',
        'lines': [
            '【取证清单】',
            '【主菜质量层】',
            '机会质量=缺',
            '风格对位=缺',
            '赛程·轮换=缺｜杯赛轮换未核',
            '比赛状态=缺',
            '方向=主不败｜弱置信=是',
            '星级=★★★☆☆',
        ],
    }]
    assert lint_quality_layer(ql_ok, day='2026-09-23') == []
    ql_lock_full_que = [{
        'header': '周三001 A vs B',
        'lines': [
            '【取证清单】',
            '【主菜质量层】',
            '机会质量=缺',
            '风格对位=缺',
            '赛程·轮换=缺',
            '比赛状态=缺',
            '方向=锁主',
            '星级=★★★★☆',
        ],
    }]
    assert any('四槽全缺' in x['message'] for x in lint_quality_layer(ql_lock_full_que, day='2026-09-23'))
    # V17.4.50 交卷二分
    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False, encoding='utf-8') as tf:
        tf.write(
            '# 测\n交卷模式=研究板\n\n'
            '## 周二001 A vs B\n'
            '伤停=未见｜ICS≈80｜PROCEED\n'
            '初盘锚=竞彩让球主-1｜水位路径=撤热\n'
            '现SP=1.2/4/8｜让球现=主-1\n'
        )
        bad_path = tf.name
    try:
        bad_secs = [{
            'header': '周二001 A vs B',
            'lines': [
                '伤停=未见｜ICS≈80｜PROCEED',
                '初盘锚=竞彩让球主-1｜水位路径=撤热',
                '现SP=1.2/4/8｜让球现=主-1',
            ],
        }]
        w_del = lint_delivery_pack(bad_secs, day='2026-09-22', filepath=bad_path)
        assert any('PROCEED' in x['message'] for x in w_del)
        assert any('初盘=' in x['message'] for x in w_del)
        with open(bad_path, 'w', encoding='utf-8') as f:
            f.write('# 测\n\n## 周二001 A vs B\n方向=锁主\n')
        w_mode = lint_delivery_pack(
            [{'header': '周二001 A vs B', 'lines': ['方向=锁主']}],
            day='2026-09-22',
            filepath=bad_path,
        )
        assert any('交卷模式' in x['message'] for x in w_mode)
    finally:
        os.unlink(bad_path)

    # V17.4.56 杯赛揭幕准度
    cup_bad = [{
        'header': '周二003 诺茨郡 vs 格里姆｜英锦标赛 · 揭幕',
        'lines': [
            '【取证清单】',
            '伤停=未见',
            '情报档=偏薄｜CAUTION',
            '方向=客不败｜弱置信=是',
            '单子倾向=不定',
            '主/次/防=1-1/0-1/1-2',
        ],
    }]
    w56 = lint_cup_unveiling_accuracy(cup_bad, day='2026-09-23')
    assert any('豁免' in x['message'] for x in w56)
    assert any('比分弃权' in x['message'] for x in w56)
    cup_ok = [{
        'header': '周二003 诺茨郡 vs 格里姆｜英锦标赛 · 揭幕',
        'lines': [
            '【取证清单】',
            '伤停=未见',
            '情报档=偏薄｜CAUTION',
            '方向=观望｜弱置信=是',
            '比分弃权',
            '进球=1-3',
            '【杯赛揭幕闸】触发=是｜豁免=无｜方向=观望｜比分=弃权',
        ],
    }]
    assert lint_cup_unveiling_accuracy(cup_ok, day='2026-09-23') == []
    cup_no = [{'header': '周一005 比利时 vs 法国｜欧国联', 'lines': [
        '【取证清单】', '交锋=欧洲杯 1-0', '比赛状态=新帅首秀', '方向=客不败',
    ]}]
    assert lint_cup_unveiling_accuracy(cup_no, day='2026-09-28')
    cup_no[0]['lines'].append('【杯赛揭幕闸】触发=否｜理由=欧国联第2轮')
    assert lint_cup_unveiling_accuracy(cup_no, day='2026-09-28') == []
    cup_no[0]['lines'][-1] = '【杯赛揭幕闸】触发=否｜理由=无'
    assert lint_cup_unveiling_accuracy(cup_no, day='2026-09-28')

    # V17.4.57 汇总表让球列
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write(
            '交卷模式=研究板\n'
            '## 周三002 日 vs 泰\n'
            '### 取证清单\n'
            '排除=客胜｜方向=锁主｜单子倾向=主胜\n'
            '【全场汇总表】\n'
            '| 编号 | 对阵 | 排除 | 推方向 | 单子倾向 | 推比分（主/次/防） | 推进球 |\n'
            '|------|------|------|--------|----------|-------------------|--------|\n'
            '| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 3-0 / 2-0 / 4-0 | 2-4 |\n'
        )
        old_path = tf.name
    try:
        w_old = lint_summary_table(
            [{'header': '周三002 日 vs 泰', 'lines': ['排除=客胜', '方向=锁主']}],
            day='2026-09-23',
            filepath=old_path,
        )
        assert any('让球' in x['message'] for x in w_old), w_old
        assert lint_summary_table(
            [{'header': '周三002 日 vs 泰', 'lines': ['排除=客胜', '方向=锁主']}],
            day='2026-09-22',
            filepath=old_path,
        ) == []
    finally:
        os.unlink(old_path)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write(
            '交卷模式=研究板\n'
            '## 周三002 日 vs 泰\n'
            '### 取证清单\n'
            '排除=客胜｜方向=锁主｜单子倾向=主胜\n'
            '【全场汇总表】\n'
            '| 编号 | 对阵 | 排除 | 推方向 | 倾向 | 让球胜平负 | 比分 | 进球 |\n'
            '|------|------|------|--------|------|------------|------|------|\n'
            '| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 让球主胜(主-2) | 3-0 / 2-0 / 4-0 | 2-4 |\n'
        )
        new_path = tf.name
    try:
        assert lint_summary_table(
            [{'header': '周三002 日 vs 泰', 'lines': ['排除=客胜', '方向=锁主']}],
            day='2026-09-23',
            filepath=new_path,
        ) == []
    finally:
        os.unlink(new_path)

    # V17.4.68 强制列
    hdr = ('| 编号 | 对阵 | 排除 | 推方向 | 倾向 | 让球胜平负 | 比分 | 进球 | 强制 |\n'
           '|---|---|---|---|---|---|---|---|---|\n')
    sec = [{'header': '周三002 日 vs 泰', 'lines': ['排除=客胜', '方向=锁主']}]
    for row, ok in [
        ('| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 让球主胜(主-2) | 3-0 / 2-0 / 4-0 | 2-4 | 主胜/3-0/2-0/4-0 |', True),
        ('| 周三002 | 日 vs 泰 | 客胜 | 主不败 | 不定 | 不定 | 比分弃权 | 1-3 | 平/1-1/1-0/0-0 |', True),
        ('| 周三002 | 日 vs 泰 | 客胜 | 主不败 | 不定 | 不定 | 比分弃权 | 1-3 | 平/1-1 |', False),
        ('| 周三002 | 日 vs 泰 | 客胜 | 主不败 | 不定 | 不定 | 比分弃权 | 1-3 | 平/1-1/1-1/0-0 |', False),
        ('| 周三002 | 日 vs 泰 | 客胜 | 主不败 | 不定 | 不定 | 比分弃权 | 1-3 | 不定/弃权 |', False),
        ('| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 让球主胜(主-2) | 3-0 / 2-0 / 4-0 | 2-4 | 平/3-0/2-0/4-0 |', False),
        ('| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 让球主胜(主-2) | 3-0 / 2-0 / 4-0 | 2-4 | 主胜/2-0/3-0/4-0 |', False),
    ]:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
            tf.write('【全场汇总表】\n' + hdr + row + '\n')
            fp = tf.name
        try:
            errs = [x for x in lint_summary_table(sec, day='2026-10-08', filepath=fp) if x['severity'] == 'ERROR']
            assert (not errs) == ok, (row, errs)
        finally:
            os.unlink(fp)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('【全场汇总表】\n| 编号 | 对阵 | 排除 | 推方向 | 倾向 | 让球胜平负 | 比分 | 进球 |\n|---|---|---|---|---|---|---|---|\n'
                 '| 周三002 | 日 vs 泰 | 客胜 | 锁主 | 主胜 | 让球主胜(主-2) | 3-0 | 2-4 |\n')
        fp = tf.name
    try:
        assert any('强制列' in x['message'] for x in lint_summary_table(sec, day='2026-10-08', filepath=fp))
        assert lint_summary_table(sec, day='2026-10-07', filepath=fp) == []
    finally:
        os.unlink(fp)

    # V17.4.99 观望不硬装
    hdr99 = ('| 编号 | 对阵 | 排除 | 推方向 | 倾向 | 让球胜平负 | 比分 | 进球 | 强制 |\n'
             '|---|---|---|---|---|---|---|---|---|\n')
    watch_row = '| 004 | 甲 vs 乙 | 暂缓 | 观望 | 不定 | 不定 | 比分弃权 | 2-3 | 不定 |\n'
    hard_row = '| 005 | 甲 vs 乙 | 暂缓 | 主不败 | 不定 | 不定 | 比分弃权 | 1-3 | 平/1-1/1-0/0-1 |\n'
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('交卷模式=下注单\n【全场汇总表】\n' + hdr99 + watch_row + hard_row)
        fp = tf.name
    try:
        errs = [x for x in lint_summary_table(sec, day='2026-11-04', filepath=fp) if x['severity'] == 'ERROR']
        assert len(errs) == 1 and '硬装' in errs[0]['message'], errs
        assert [x for x in lint_summary_table(sec, day='2026-11-03', filepath=fp) if x['severity'] == 'ERROR' and '观望' in x['message']] == []
    finally:
        os.unlink(fp)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('交卷模式=下注单\n')
        fp = tf.name
    try:
        ok_sec = [{'header': '周三004 甲 vs 乙', 'lines': [
            '排除=暂缓｜理由=近况对不上', '方向=观望｜倾向=不定',
        ]}]
        bad_sec = [{'header': '周三005 甲 vs 乙', 'lines': [
            '排除=暂缓｜理由=两边都有新缺', '方向=主不败｜倾向=不定',
        ]}]
        assert lint_02_must_direction(ok_sec, day='2026-11-04', filepath=fp) == []
        assert any('硬装' in x['message'] for x in lint_02_must_direction(bad_sec, day='2026-11-04', filepath=fp))
        assert lint_02_must_direction(bad_sec, day='2026-11-03', filepath=fp) == []
        bare = [{'header': '周三006 甲 vs 乙', 'lines': ['方向=观望｜倾向=不定']}]
        assert any('弃因' in x['message'] for x in lint_02_must_direction(bare, day='2026-11-04', filepath=fp))
    finally:
        os.unlink(fp)

    import contextlib, io, tempfile as _tf
    with _tf.TemporaryDirectory() as td:
        p = os.path.join(td, '2026-09-24', '01.md')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8') as f:
            f.write('## 周四002 韩国 vs 厄瓜多尔｜骨架\n排除=暂缓｜理由=情报档偏薄\n方向=客不败\n')
        with contextlib.redirect_stdout(io.StringIO()):
            items = run_lint(p)['items']
    assert not [i for i in items if i['rule'] == 'lint_cold_upset_banner'], 'day 须从路径推断，骨架免冷门预防'

    # V17.4.77 比分篮净胜≥3
    bad_pack = [{'header': '周四003 波 vs 勒', 'lines': [
        '方向=锁客*',
        '净胜档=中胜',
        '【比分推荐 · Top3】0-2 / 1-3 / 1-2',
    ]}]
    assert any(
        '净胜' in x['message']
        for x in lint_score_pack(bad_pack, day='2026-10-16')
    ), lint_score_pack(bad_pack, day='2026-10-16')
    good_pack = [{'header': '周四012 本 vs 凯', 'lines': [
        '方向=锁主*',
        '净胜档=中胜偏屠杀',
        '【深让可锁】初盘=竞彩现盘',
        '【比分推荐 · Top3】3-0 / 2-0 / 3-1',
    ]}]
    assert lint_score_pack(good_pack, day='2026-10-16') == []
    assert lint_score_pack(bad_pack, day='2026-10-15') == []
    # 禁锁客 / 双新军锁主闸 不得触发
    no_lock = [{'header': '周四005 萨 vs 米', 'lines': [
        '方向=客不败｜禁锁客',
        '【双新军锁主闸】触发=否',
        '净胜档=小胜或平',
        '【比分推荐 · Top3】0-1 / 1-1 / 1-2',
    ]}]
    assert lint_score_pack(no_lock, day='2026-10-16') == []

    # V17.4.80 低结构场≤1张票 + 强弱对位
    hub_sec = [{'header': '周一001 蒙 vs 卡', 'lines': [
        '【取证清单】', '排除=主胜｜理由=主双中卫伤停',
        '【低结构平优先闸】触发=draw_priority',
    ]}]
    assert any('强弱对位' in x['message'] for x in lint_hub_pairing(hub_sec, day='2026-10-20'))
    hub_sec[0]['lines'].append('【强弱对位】被排方强项=主进攻｜对方弱项=客虚高防守｜打得到=是')
    assert any('禁排' in x['message'] for x in lint_hub_pairing(hub_sec, day='2026-10-20'))
    assert lint_hub_pairing(hub_sec, day='2026-10-19') == []

    # V17.4.92 伤停排除须核心缺+打不了
    inj = lambda extra: [x['message'] for x in lint_hub_pairing(
        [{'header': '周四003 甲 vs 乙', 'lines': ['排除=客胜｜理由=客伤停重｜质疑=无'] + extra}],
        day='2026-10-23') if '伤停排除' in x['message']]
    assert inj([]) and inj(['【伤停排除】核心缺=缺｜打不了=无'])
    assert inj(['【伤停排除】核心缺=双中卫+门将｜打不了=守不住定位球｜缺几场=新缺']) == []
    # V17.4.93 旧缺/待证 → 不能当排除理由
    assert inj(['【伤停排除】核心缺=双中卫｜打不了=守不住定位球｜缺几场=已缺3场'])
    assert inj(['【伤停排除】核心缺=双中卫｜打不了=守不住定位球｜缺几场=待证'])
    assert inj(['【伤停排除】核心缺=双中卫｜打不了=守不住定位球'])
    assert [x for x in lint_hub_pairing(
        [{'header': '周四003 甲 vs 乙', 'lines': ['排除=客胜｜理由=客伤停重']}], day='2026-10-22'
    ) if '伤停排除' in x['message']] == []
    assert [x for x in lint_hub_pairing(
        [{'header': '周四003 甲 vs 乙', 'lines': ['排除=客胜｜理由=客连败战意低']}], day='2026-10-23'
    ) if '伤停排除' in x['message']] == []
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('博=4元｜001让负 × 007让负\n大博=2元｜001让负 × 002让胜\n')
        fp = tf.name
    try:
        hub_sec[0]['lines'][-1] = '【强弱对位】被排方强项=主进攻｜对方弱项=客锋线｜打得到=否'
        assert any('共同胆' in x['message'] for x in lint_hub_pairing(hub_sec, day='2026-10-20', filepath=fp))
    finally:
        os.unlink(fp)

    # V17.4.81 没边空仓 + 押客禁胆 + 排主胜须主场
    edge_sec = [{'header': '周一001 蒙 vs 卡', 'lines': [
        '【取证清单】', '排除=主胜｜理由=主双中卫伤停',
        '【强弱对位】被排方强项=主进攻｜对方弱项=客锋线｜打得到=否',
    ]}]
    assert any('主场' in x['message'] for x in lint_edge_hub(edge_sec, day='2026-10-20'))
    edge_sec[0]['lines'][-1] = (
        '【强弱对位】被排方强项=主进攻｜对方弱项=客锋线｜打得到=否｜主场=挡不住'
    )
    assert any('挡不住' in x['message'] for x in lint_edge_hub(edge_sec, day='2026-10-20'))
    edge_sec[0]['lines'][-1] = (
        '【强弱对位】被排方强项=主进攻｜对方弱项=客锋线｜打得到=否｜主场=挡得住'
    )
    assert lint_edge_hub(edge_sec, day='2026-10-20') == []
    assert lint_edge_hub(edge_sec, day='2026-10-19') == []
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write(
            '【今日票面】\n'
            '博=4元｜001让负 × 007让负\n'
            '大博=2元｜001让负 × 002让胜\n'
        )
        fp81 = tf.name
    try:
        msgs = lint_edge_hub(edge_sec, day='2026-10-20', filepath=fp81)
        assert any('账本' in x['message'] for x in msgs)
        assert any('押客' in x['message'] or '共同胆' in x['message'] for x in msgs)
    finally:
        os.unlink(fp81)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write(
            '【今日票面】\n'
            '方案=空仓｜弃因=没边\n'
        )
        fp81b = tf.name
    try:
        assert lint_edge_hub(edge_sec, day='2026-10-20', filepath=fp81b) == []
    finally:
        os.unlink(fp81b)

    # V17.4.82 候选须【市场漏】
    mkt_sec = [{'header': '周二010 波尔图 vs 埃因霍温', 'lines': ['【取证清单】']}]
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('【票面候选】≤3｜010｜剔=其余\n')
        fp82 = tf.name
    try:
        assert any('市场漏' in x['message'] for x in lint_market_edge(mkt_sec, day='2026-10-21', filepath=fp82))
        assert lint_market_edge(mkt_sec, day='2026-10-20', filepath=fp82) == []
        mkt_sec[0]['lines'].append('【市场漏】押=锁主｜隐含=66%')
        assert [x['severity'] for x in lint_market_edge(mkt_sec, day='2026-10-21', filepath=fp82)] == ['ERROR']
        mkt_sec[0]['lines'][-1] = '【市场漏】押=锁主｜隐含=66%｜我估=68%｜漏=客双后腰停赛开盘后才出'
        assert [x['severity'] for x in lint_market_edge(mkt_sec, day='2026-10-21', filepath=fp82)] == ['WARN']
        mkt_sec[0]['lines'][-1] = '【市场漏】押=锁主｜隐含=66%｜我估=75%｜漏=无'
        assert [x['severity'] for x in lint_market_edge(mkt_sec, day='2026-10-21', filepath=fp82)] == ['WARN']
        mkt_sec[0]['lines'][-1] = '【市场漏】押=锁主｜隐含=66%｜我估=75%｜漏=客双后腰停赛开盘后才出'
        assert lint_market_edge(mkt_sec, day='2026-10-21', filepath=fp82) == []
    finally:
        os.unlink(fp82)

    # V17.4.84 每张票≥2场（禁单关；三串放行）
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('【今日票面】\n稳=4元｜001胜+平×002主胜×003让胜｜2倍\n博=2元｜005让胜｜单关\n大博=空｜弃因=010主胜太低\n账本=过\n')
        fp84 = tf.name
    try:
        msgs = [x['message'] for x in lint_edge_hub([], day='2026-10-21', filepath=fp84) if '单关' in x['message']]
        assert len(msgs) == 1
        assert not any('单关' in x['message'] for x in lint_edge_hub([], day='2026-10-20', filepath=fp84))
    finally:
        os.unlink(fp84)

    # V17.4.85 翻倍=过；CAUTION场须复式
    c_sec = [{'header': '周二001 费 vs 斯', 'lines': ['动作=CAUTION｜弱置信=是']}]
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('【今日票面】\n博=12元｜010让胜×001主胜｜9元\n账本=过\n')
        fp85 = tf.name
    try:
        msgs = [x['message'] for x in lint_edge_hub(c_sec, day='2026-10-21', filepath=fp85)]
        assert any('翻倍' in m for m in msgs) and any('复式' in m for m in msgs)
        with open(fp85, 'w', encoding='utf-8') as f:
            f.write('【今日票面】\n博=12元｜010让胜×001胜/平｜分注9+3\n账本=过｜翻倍=过\n')
        assert lint_edge_hub(c_sec, day='2026-10-21', filepath=fp85) == []
        assert lint_edge_hub(c_sec, day='2026-10-20', filepath=fp85) == []
    finally:
        os.unlink(fp85)

    # V17.4.86 候选 01a 须【三页取证】
    with tempfile.TemporaryDirectory() as td:
        fp86 = os.path.join(td, '01-竞彩分析.md')
        with open(fp86, 'w', encoding='utf-8') as f:
            f.write('【票面候选】≤3｜010｜剔=其余\n过程=01a-认真拆-010.md\n')
        side86 = os.path.join(td, '01a-认真拆-010.md')
        base = '【近况比分表】\n【赛程前后】\n【排除因果】\n【反剧本因果】\n'
        with open(side86, 'w', encoding='utf-8') as f:
            f.write(base)
        style = lambda d: [x for x in lint_process_sidecar([], day=d, filepath=fp86) if '三页取证' in x['message']]
        assert len(style('2026-10-21')) == 1 and style('2026-10-20') == []
        with open(side86, 'w', encoding='utf-8') as f:
            f.write(base + '【三页取证】教练=法里奥利控节奏｜裁判=谢伯特偏松｜猫=贝德纳雷克回归(已核)\n')
        assert style('2026-10-21') == []

    # V17.4.87 账本单关：SP≥2.0｜我估≥40%｜≤4元 放行（免 CAUTION 复式）；不达标/稳仍拦
    s_sec = [{'header': '周三010 拜仁 vs 阿森纳', 'lines': ['动作=CAUTION｜弱置信=是']}]
    def single87(ticket_line, d='2026-10-21'):
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
            tf.write(f'【今日票面】\n{ticket_line}\n账本=过｜翻倍=过\n')
            fp = tf.name
        try:
            return [x['message'] for x in lint_edge_hub(s_sec, day=d, filepath=fp)]
        finally:
            os.unlink(fp)
    assert single87('博=4元｜010拜仁胜 单关｜SP=2.03｜我估44%') == []
    assert any('单关' in m for m in single87('博=4元｜010拜仁胜 单关｜SP=1.91｜我估45%'))
    assert any('单关' in m for m in single87('博=4元｜010拜仁胜 单关｜SP=2.03｜我估35%'))
    assert any('单关' in m for m in single87('博=6元｜010拜仁胜 单关｜SP=2.03｜我估44%'))
    assert any('单关' in m for m in single87('稳=4元｜010拜仁胜 单关｜SP=2.03｜我估44%'))
    assert any('复式' in m for m in single87('博=4元｜010拜仁胜×001主胜｜分注'))

    # V17.4.91：不败拧主胜单选进稳 → ERROR；【今日票面】外叙述不算票
    with tempfile.TemporaryDirectory() as td91:
        fp91 = os.path.join(td91, '01-竞彩分析.md')
        with open(fp91, 'w', encoding='utf-8') as f:
            f.write(
                '交卷模式=下注单\n【票面候选】≤3｜003｜012｜剔=叙述里稳=003主胜别当真\n'
                '## 周四003 甲 vs 乙\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '现SP=1.36/4.60/5.65\n'
                '## 周四012 丙 vs 丁\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '现SP=1.90/3.45/3.20\n'
                '【今日票面】\n预算=12元\n'
                '稳=8元｜003主胜×012主胜｜1注×4倍｜翻倍=过\n'
                '博=空\n账本=过｜翻倍=过\n'
            )
        bad91 = lint_today_ticket(
            parse_sections(fp91), day='2026-10-22', filepath=fp91,
        )
        assert any('不败' in w.get('message', '') for w in bad91), bad91
        with open(fp91, 'w', encoding='utf-8') as f:
            f.write(
                '交卷模式=下注单\n【票面候选】≤3｜003｜012\n'
                '## 周四003 甲 vs 乙\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '现SP=1.36/4.60/5.65\n'
                '## 周四012 丙 vs 丁\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '现SP=1.90/3.45/3.20\n'
                '【今日票面】\n预算=12元\n'
                '稳=8元｜003让平(主-1)×012胜/平｜分注4+4｜翻倍=过\n'
                '博=空\n账本=过｜翻倍=过\n'
            )
        ok91 = lint_today_ticket(
            parse_sections(fp91), day='2026-10-22', filepath=fp91,
        )
        assert not any('不败' in w.get('message', '') and w.get('severity') == 'ERROR' for w in ok91), ok91
        # V17.4.94：同一张 稳 含让平，10-23 起 ERROR；10-22 旧稿不追溯
        rp = lambda d: [w for w in lint_today_ticket(parse_sections(fp91), day=d, filepath=fp91)
                        if '让平禁进稳' in w.get('message', '')]
        assert rp('2026-10-23') and rp('2026-10-22') == []
        with open(fp91, 'w', encoding='utf-8') as f:
            f.write(
                '交卷模式=下注单\n【票面候选】≤3｜003｜012\n'
                '## 周四003 甲 vs 乙\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '## 周四012 丙 vs 丁\n方向=主不败｜倾向=主胜\n动作=PROCEED｜情报档=充足\n'
                '【今日票面】\n预算=12元\n'
                '稳=空｜弃因=翻倍不过\n'
                '博=4元｜003让平(主-1)×012胜/平｜分注2+2｜翻倍=过\n账本=过｜翻倍=过\n'
            )
        assert rp('2026-10-23') == []
        # V17.4.95：稳只须 回本=过；博仍须 翻倍=过
        def nl(body, d='2026-10-23'):
            with open(fp91, 'w', encoding='utf-8') as f:
                f.write('交卷模式=下注单\n【今日票面】\n预算=12元\n' + body)
            return [w.get('message', '') for w in lint_edge_hub(parse_sections(fp91), day=d, filepath=fp91)
                    if w.get('severity') == 'ERROR' and ('回本' in w.get('message', '') or '翻倍' in w.get('message', ''))]
        assert not nl('稳=8元｜003主胜×012胜/平｜分注6+2｜回本=过\n博=空\n账本=过\n')
        assert any('回本' in m for m in nl('稳=8元｜003主胜×012胜/平｜分注6+2\n博=空\n账本=过\n'))
        assert any('翻倍' in m for m in nl('稳=8元｜003主胜×012胜/平｜回本=过\n博=4元｜005胜×007胜｜1注×2倍\n账本=过\n'))
        assert not nl('稳=8元｜003主胜×012胜/平｜翻倍=过\n博=空\n账本=过｜翻倍=过\n', d='2026-10-22')
        # V17.4.97：10-27 起稳票回到 翻倍=过，只写 回本=过 不够
        assert any('翻倍' in m for m in nl('稳=8元｜003主胜×012胜/平｜回本=过\n博=空\n账本=过\n', d='2026-10-27'))
        assert not nl('稳=8元｜003主胜×012主胜｜1注×4倍｜翻倍=过\n博=空\n账本=过｜翻倍=过\n', d='2026-10-27')
        assert rp(V18_DAY) == []

    # V18：旧硬闸只做历史回放；新稿由概率、保守EV和弃权口径交付。
    assert lint_score_pack(bad_pack, day=V18_DAY) == []
    assert lint_low_structure_weld(hub_sec, day=V18_DAY) == []
    assert lint_cup_unveiling_accuracy(hub_sec, day=V18_DAY) == []
    assert lint_deep_lock_receipt(hub_sec, day=V18_DAY) == []
    assert lint_euro_deep_away(hub_sec, day=V18_DAY) == []
    assert lint_dual_debut_lock(hub_sec, day=V18_DAY) == []
    assert lint_deep_away_trap(hub_sec, day=V18_DAY) == []
    assert lint_both_score(hub_sec, day=V18_DAY) == []
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
        tf.write('【今日票面】\n稳=4元｜001让平(主-1)×001主胜｜1注×2倍\n账本=过｜EV审计=过\n')
        fp18 = tf.name
    try:
        msgs18 = [w['message'] for w in lint_edge_hub([], day=V18_DAY, filepath=fp18)]
        assert not any('翻倍' in m or '押客' in m or '单关' in m or '复式' in m for m in msgs18), msgs18
        with open(fp18, 'w', encoding='utf-8') as f:
            f.write('【今日票面】\n稳=4元｜001让平(主-1)×002主胜\n账本=过\n')
        assert any('EV审计' in w['message'] for w in lint_edge_hub([], day=V18_DAY, filepath=fp18))
    finally:
        os.unlink(fp18)
    forced18_text = ('| 编号 | 对阵 | 排除 | 推方向 | 倾向 | 让球胜平负 | 比分 | 进球 | 强制 |\n'
                     '|---|---|---|---|---|---|---|---|---|\n'
                     '| 001 | 甲 vs 乙 | 客胜 | 锁主 | 主胜 | 未估 | 未估 | 弃权 | 主胜/未估 |\n')
    assert _lint_forced_col(forced18_text, day=V18_DAY) == []

    # V18.1：玩法路由 + 在售SP采齐 + 研究玩法与实际出票分层
    route_base = (
        '【票面候选】≤3｜005｜001｜剔=其余\n'
        '## 周四005 甲 vs 乙\n'
        'JC_SP=2.10/3.40/3.30｜SP_TS=2026-11-13T10:00+08\n'
        'HHAD_SP=未开售｜让球线=·｜SP_TS=·\n'
        'TTG_SP=1.95｜SP_TS=2026-11-13T10:00+08\n'
        'CRS_SP=未开售｜SP_TS=·\n'
        '在售=胜平负、总进球｜已采=胜平负、总进球｜缺=让球、比分（未开售）\n'
        '【玩法路由】路由=总进球｜依据=方向分不清/总λ稳｜总λ=3.16\n'
        '研究玩法=总进球｜场次=005｜选项=4-5球｜实际SP=1.95｜p_model=38.0%｜EV=-25.9%｜保守EV=-31.0%｜标签=非正EV\n'
        '## 周四001 丙 vs 丁\n'
        'JC_SP=1.80/3.50/4.20｜SP_TS=·\n'
        '在售=胜平负｜已采=胜平负｜缺=无\n'
        '【玩法路由】路由=胜平负｜依据=方向清/净胜不清｜总λ=2.40\n'
        '研究玩法=胜平负复式｜场次=001｜选项=平+客胜｜档数=2｜本金=4元｜命中概率=83.1%｜EV=-9.4%｜标签=非正EV\n'
        '【今日票面】\n方案=空仓｜弃因=保守EV不足\n'
    )

    def route(text, d=PLAY_ROUTE_DAY):
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as tf:
            tf.write(text)
            fp = tf.name
        try:
            return lint_play_routing(parse_sections(fp), day=d, filepath=fp)
        finally:
            os.unlink(fp)

    base_route = route(route_base)
    assert [w for w in base_route if w['severity'] == 'ERROR'] == [], base_route
    assert route(route_base, d=V18_DAY) == []
    assert any('玩法路由' in w['message'] for w in route(route_base.replace(
        '【玩法路由】路由=总进球｜依据=方向分不清/总λ稳｜总λ=3.16\n', '')))
    assert any('TTG_SP' in w['message'] for w in route(route_base.replace(
        'TTG_SP=1.95｜SP_TS=2026-11-13T10:00+08\n', '')))
    assert any('标签' in w['message'] for w in route(route_base.replace('｜标签=非正EV\n', '\n', 1)))
    assert any('不符' in w['message'] for w in route(route_base.replace('EV=-25.9%', 'EV=-5.0%', 1)))
    assert any('档数' in w['message'] for w in route(route_base.replace('｜档数=2', '')))
    assert any('票面' in w['message'] for w in route(route_base.replace(
        '【今日票面】\n方案=空仓',
        '【今日票面】\n研究玩法=总进球｜场次=005｜选项=4-5球｜实际SP=1.95｜p_model=38.0%｜EV=-25.9%｜标签=非正EV\n方案=空仓')))
    assert any(w['severity'] == 'ERROR' and '观望' in w['message'] for w in route(route_base.replace(
        '路由=总进球｜', '路由=观望、总进球｜')))
    assert any(w['severity'] == 'WARN' and '未开售' in w['message'] for w in route(route_base.replace(
        '路由=总进球｜', '路由=让球、总进球｜')))
    assert any('不在【票面候选】' in w['message'] for w in route(route_base.replace('场次=005', '场次=009')))

    print('self-check historical gates + V18 EV/optional-score + V18.1 play-routing rules: ok')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="V18 日稿 lint；旧硬规则按日期回放")
    parser.add_argument('file', nargs='?', help='草稿 markdown 文件路径')
    parser.add_argument('--day', help='日期阈值 (YYYY-MM-DD)，小于此日的旧稿不检查新规则', default=None)
    parser.add_argument('--self-check', action='store_true', help='解析标题自检')
    args = parser.parse_args()

    if args.self_check:
        _self_check()
        sys.exit(0)
    if not args.file:
        parser.error('需要草稿路径，或用 --self-check')

    report = run_lint(args.file, args.day)
    sys.exit(1 if report['errors'] else 0)
