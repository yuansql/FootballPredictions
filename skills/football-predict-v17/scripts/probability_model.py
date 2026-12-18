#!/usr/bin/env python3
"""统一的胜平负/让球/总进球概率与真实 EV 计算。"""
from __future__ import annotations

import math


def devig_multiplicative(odds):
    values = [float(value) for value in odds]
    if len(values) < 2 or any(not math.isfinite(value) or value <= 1 for value in values):
        raise ValueError('赔率须为至少两个大于 1 的有限数')
    inverse = [1 / value for value in values]
    overround = sum(inverse)
    return tuple(value / overround for value in inverse)


def blend_with_market(p_model, odds, *, weight=None):
    """仅供已完成样本外验证的市场融合模型使用。

    目标 SP 生成的市场概率不能默认混入 p_model 后再用同一 SP 算 EV。
    未传入经过验证的 weight 时直接拒绝，避免把市场价格重复计入价值判断。
    """
    if weight is None:
        raise ValueError('市场融合权重必须来自样本外验证；未验证时只使用 p_model，p_market 仅作参照')
    weight = float(weight)
    if not math.isfinite(weight) or not 0 <= weight <= 1:
        raise ValueError('市场融合权重须在 0..1')
    market = devig_multiplicative(odds)
    if len(market) != len(p_model):
        raise ValueError('p_model 与赔率项数不一致')
    final = tuple(weight * float(m) + (1 - weight) * k for m, k in zip(p_model, market))
    gap = max(abs(float(m) - k) for m, k in zip(p_model, market))
    return market, final, gap


def break_even_probability(sp):
    value = float(sp)
    if not math.isfinite(value) or value <= 1:
        raise ValueError('实际 SP 须为大于 1 的有限数')
    return 1 / value


def expected_value(p_model, sp):
    probability = float(p_model)
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError('模型概率须在 0..1')
    return probability * float(sp) - 1


def poisson_probabilities(lam, tail_tolerance=1e-4, max_goals=30):
    mean = float(lam)
    tolerance = float(tail_tolerance)
    if not math.isfinite(mean) or mean <= 0:
        raise ValueError('λ 须为正有限数')
    if not 0 < tolerance < 0.05:
        raise ValueError('tail_tolerance 须在 0..0.05')
    probabilities = [math.exp(-mean)]
    total = probabilities[0]
    for goals in range(1, max_goals + 1):
        probabilities.append(probabilities[-1] * mean / goals)
        total += probabilities[-1]
        if goals >= math.ceil(mean) and 1 - total <= tolerance:
            return tuple(probabilities)
    raise ValueError('λ 过大或 max_goals 太小，尾部未达到精度要求')


# 基础模型不加低比分修正。Dixon-Coles ρ 只允许由验证过的模型显式传入。
DC_RHO = 0.0


def _dc_tau(home_goals, away_goals, lambda_home, lambda_away, rho):
    if home_goals == 0 and away_goals == 0:
        return 1 - lambda_home * lambda_away * rho
    if home_goals == 0 and away_goals == 1:
        return 1 + lambda_home * rho
    if home_goals == 1 and away_goals == 0:
        return 1 + lambda_away * rho
    if home_goals == 1 and away_goals == 1:
        return 1 - rho
    return 1.0


def score_matrix(lambda_home, lambda_away, tail_tolerance=1e-4, rho=DC_RHO):
    home = poisson_probabilities(lambda_home, tail_tolerance)
    away = poisson_probabilities(lambda_away, tail_tolerance)
    rho = float(rho)
    taus = [_dc_tau(i, j, float(lambda_home), float(lambda_away), rho) for i in (0, 1) for j in (0, 1)]
    if min(taus) < 0:
        raise ValueError(f'ρ={rho} 对 λ=({lambda_home},{lambda_away}) 越界，低比分格出现负概率')
    matrix = tuple(tuple(h * a * _dc_tau(i, j, lambda_home, lambda_away, rho)
                         for j, a in enumerate(away)) for i, h in enumerate(home))
    coverage = sum(map(sum, matrix))
    return {'home': home, 'away': away, 'matrix': matrix, 'coverage': coverage, 'rho': rho}


def _normalized(matrix):
    coverage = sum(map(sum, matrix))
    if coverage <= 0:
        raise ValueError('比分矩阵无概率质量')
    return coverage


def result_probabilities(model):
    matrix = model['matrix']
    coverage = _normalized(matrix)
    home = sum(cell for i, row in enumerate(matrix) for j, cell in enumerate(row) if i > j)
    draw = sum(row[i] for i, row in enumerate(matrix) if i < len(row))
    away = sum(cell for i, row in enumerate(matrix) for j, cell in enumerate(row) if i < j)
    return tuple(value / coverage for value in (home, draw, away))


def handicap_probabilities(model, home_handicap):
    line = int(home_handicap)
    matrix = model['matrix']
    coverage = _normalized(matrix)
    buckets = [0.0, 0.0, 0.0]
    for home, row in enumerate(matrix):
        for away, probability in enumerate(row):
            adjusted = home + line - away
            buckets[0 if adjusted > 0 else 1 if adjusted == 0 else 2] += probability
    return tuple(value / coverage for value in buckets)


def total_goals_probabilities(model):
    matrix = model['matrix']
    coverage = _normalized(matrix)
    totals = [0.0] * (len(matrix) + len(matrix[0]) - 1)
    for home, row in enumerate(matrix):
        for away, probability in enumerate(row):
            totals[home + away] += probability
    return tuple(value / coverage for value in totals)


def top_scores(model, limit=3):
    matrix = model['matrix']
    scores = [(home, away, probability) for home, row in enumerate(matrix)
              for away, probability in enumerate(row)]
    return tuple(sorted(scores, key=lambda item: item[2], reverse=True)[:limit])


def brier_score(probabilities, outcome_index):
    if len(probabilities) != 3 or outcome_index not in (0, 1, 2):
        raise ValueError('Brier 输入须为三项概率和 0/1/2 结果索引')
    return sum((probability - float(index == outcome_index)) ** 2
               for index, probability in enumerate(probabilities))


def log_loss(probabilities, outcome_index, epsilon=1e-15):
    if outcome_index not in (0, 1, 2):
        raise ValueError('结果索引须为 0/1/2')
    probability = min(max(float(probabilities[outcome_index]), epsilon), 1 - epsilon)
    return -math.log(probability)
