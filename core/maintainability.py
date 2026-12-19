"""정비도 계산 (MIL-HDBK-470A 4.4.1.6, 4.4.3).

- 실제 고장 정비 시간 Mct = 진단 + 접근 + 교체 + 재조립 + 조정·시험 (IEC 용어로 MACMT의 표본)
- 복구 시간 = 고장 발견 전 시간 + 행정 지연 + 물류 지연 + Mct (IEC 60050-192-07-23의 표본)
- 수리 시간 분포는 로그정규로 다룬다 (470A 식 7~9).
"""
from __future__ import annotations

import math
from typing import Mapping, Sequence

import numpy as np
from scipy import stats

ACTIVE_COMPONENTS = ("diagnosis", "access", "replace", "reassemble", "adjust_test")
DELAY_COMPONENTS = ("detection", "admin_delay", "logistic_delay")


def active_time(rec: Mapping[str, float]) -> float:
    return float(sum(rec.get(k, 0.0) for k in ACTIVE_COMPONENTS))


def restoration_time(rec: Mapping[str, float]) -> float:
    return active_time(rec) + float(sum(rec.get(k, 0.0) for k in DELAY_COMPONENTS))


def predicted_mttr(failure_rates: Sequence[float], mct: Sequence[float]) -> float:
    """정비도 예측: Σ(λi × Mct_i) / Σλi (470A 4.4.1.6)."""
    lam = np.asarray(failure_rates, float)
    return float((lam * np.asarray(mct, float)).sum() / lam.sum())


def lognormal_fit(times: Sequence[float], max_percentile: float = 0.95) -> dict:
    """로그정규 적합 (470A 식 7·8). 평균 = exp(μ + σ²/2), 중앙값 = exp(μ)."""
    x = np.log(np.asarray(times, float))
    mu, sigma = float(x.mean()), float(x.std(ddof=1))
    return {
        "mu": mu,
        "sigma": sigma,
        "mean": math.exp(mu + sigma**2 / 2),
        "median": math.exp(mu),
        "max": math.exp(mu + stats.norm.ppf(max_percentile) * sigma),
        "max_percentile": max_percentile,
    }


def component_reduction(before: Sequence[Mapping[str, float]], after: Sequence[Mapping[str, float]]) -> dict:
    """형식지화 전후 요소별 평균 시간과 단축 시간."""
    out = {}
    for k in DELAY_COMPONENTS + ACTIVE_COMPONENTS:
        b = float(np.mean([r.get(k, 0.0) for r in before])) if before else float("nan")
        a = float(np.mean([r.get(k, 0.0) for r in after])) if after else float("nan")
        out[k] = {"before": b, "after": a, "reduction": b - a}
    return out
