"""신뢰도·가용도 계산.

용어 (IEC 60050-192 / IEC 61703):
- MTBF  평균 고장 간 동작 시간 (192-05-13)
- MTTR  평균 복구 시간, mean time to restoration (192-07-23): 고장 시점부터 복구까지
- MACMT 평균 실제 고장 정비 시간 (192-07-22): MIL-HDBK-470A의 Mct
- MDT   평균 정지 시간 (192-08-10): 고장·예방 정비 정지를 모두 포함

가용도:
- inherent   Ai = MTBF / (MTBF + MACMT)          설계 수준 (MIL-HDBK-470A 식 1, 338B 식 5.107)
- asymptotic A  = MTBF / (MTBF + MTTR)           고장 정지만 반영한 정상 상태 가용도 (IEC 61703 6.4)
- achieved   Aa = MTBM / (MTBM + M̄)              예방 정비 포함, 지연 제외 (338B 식 5.106)
- operational Ao = MTBM / (MTBM + MDT)            지연까지 포함 (470A 식 2)
- ISO 22400 가용률 = APT / PBT 는 다른 지표이므로 iso22400_availability()로 따로 둔다.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations
from typing import Sequence

import numpy as np

PERIOD_HOURS = 8760.0


# ---------------------------------------------------------------- 신뢰도
def reliability_exponential(t: float, mtbf: float) -> float:
    return math.exp(-t / mtbf)


def reliability_weibull(t: float, eta: float, beta: float) -> float:
    return math.exp(-((t / eta) ** beta))


def weibull_mean(eta: float, beta: float) -> float:
    return eta * math.gamma(1.0 + 1.0 / beta)


def weibull_eta_from_mean(mean: float, beta: float) -> float:
    return mean / math.gamma(1.0 + 1.0 / beta)


# ---------------------------------------------------------------- 가용도 식
def _ratio(up: float, down: float) -> float:
    if up < 0 or down < 0:
        raise ValueError("시간은 0 이상이어야 한다")
    return up / (up + down) if up + down > 0 else float("nan")


def inherent_availability(mtbf: float, macmt: float) -> float:
    return _ratio(mtbf, macmt)


def asymptotic_availability(mtbf: float, mttr: float) -> float:
    return _ratio(mtbf, mttr)


def achieved_availability(mtbm: float, mean_active_maintenance: float) -> float:
    return _ratio(mtbm, mean_active_maintenance)


def operational_availability(mtbm: float, mdt: float) -> float:
    return _ratio(mtbm, mdt)


def iso22400_availability(actual_production_time: float, planned_busy_time: float) -> float:
    """ISO 22400-2 가용률 = APT / PBT. RAM 가용도(Ai·Aa·Ao)와 다른 지표다."""
    return actual_production_time / planned_busy_time


def expected_hours(availability: float, period: float = PERIOD_HOURS) -> dict:
    return {"up_hours": availability * period, "down_hours": (1 - availability) * period}


# ---------------------------------------------------------------- RBD
def series(avail: Sequence[float]) -> float:
    return float(np.prod(avail))


def parallel(avail: Sequence[float]) -> float:
    return float(1 - np.prod([1 - a for a in avail]))


def k_out_of_n(k: int, avail: Sequence[float]) -> float:
    """n개 가운데 k개 이상 동작할 확률 (서로 다른 가용도 허용)."""
    n = len(avail)
    total = 0.0
    for m in range(k, n + 1):
        for up in combinations(range(n), m):
            p = 1.0
            for i in range(n):
                p *= avail[i] if i in up else 1 - avail[i]
            total += p
    return total


# ---------------------------------------------------------------- 기록에서 지표 계산
@dataclass
class RamMetrics:
    period: float
    n_failures: int
    n_pm: int
    operating_hours: float
    mtbf: float
    mttr: float
    macmt: float
    mad: float
    mld: float
    mtbm: float
    mdt: float
    mean_active_maintenance: float
    inherent: float
    asymptotic: float
    achieved: float
    operational: float
    observed: float

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def metrics_from_records(
    restoration_hours: Sequence[float],
    active_corrective_hours: Sequence[float],
    admin_delay_hours: Sequence[float],
    logistic_delay_hours: Sequence[float],
    pm_hours: Sequence[float],
    period: float = PERIOD_HOURS,
) -> RamMetrics:
    """고장·예방 정비 기록 한 장비분으로 지표를 계산한다.

    restoration_hours: 고장마다 복구 시간 (고장 시점 → 복구)
    active_corrective_hours: 고장마다 실제 정비 시간 (진단·접근·교체·재조립·조정·시험)
    pm_hours: 예방 정비마다 정지 시간
    """
    ttr = np.asarray(restoration_hours, float)
    act = np.asarray(active_corrective_hours, float)
    pm = np.asarray(pm_hours, float)
    n_f, n_pm = len(ttr), len(pm)
    down = ttr.sum() + pm.sum()
    op = period - down
    nan = float("nan")
    mtbf = op / n_f if n_f else float("inf")
    mttr = float(ttr.mean()) if n_f else nan
    macmt = float(act.mean()) if n_f else nan
    n_m = n_f + n_pm
    mtbm = op / n_m if n_m else float("inf")
    mdt = down / n_m if n_m else nan
    m_active = (act.sum() + pm.sum()) / n_m if n_m else nan
    return RamMetrics(
        period=period, n_failures=n_f, n_pm=n_pm, operating_hours=op,
        mtbf=mtbf, mttr=mttr, macmt=macmt,
        mad=float(np.mean(admin_delay_hours)) if n_f else nan,
        mld=float(np.mean(logistic_delay_hours)) if n_f else nan,
        mtbm=mtbm, mdt=mdt, mean_active_maintenance=m_active,
        inherent=inherent_availability(mtbf, macmt) if n_f else 1.0,
        asymptotic=asymptotic_availability(mtbf, mttr) if n_f else 1.0,
        achieved=achieved_availability(mtbm, m_active) if n_m else 1.0,
        operational=operational_availability(mtbm, mdt) if n_m else 1.0,
        observed=op / period,
    )


# ---------------------------------------------------------------- 몬테카를로
@dataclass
class EquipmentModel:
    mtbf: float
    beta: float = 1.0                 # 와이블 형상 모수 (1 = 지수)
    ttr_median: float = 1.0           # 복구 시간 로그정규 중앙값
    ttr_sigma: float = 0.5            # 로그 표준편차


def simulate_uptime(model: EquipmentModel, period: float, rng: np.random.Generator) -> np.ndarray:
    """한 장비의 [0, period] 구간 정지 구간 목록 (시작, 끝). 복구 후 새것과 같다고 본다."""
    eta = weibull_eta_from_mean(model.mtbf, model.beta)
    t, downs = 0.0, []
    while True:
        t += eta * rng.weibull(model.beta)
        if t >= period:
            break
        d = rng.lognormal(math.log(model.ttr_median), model.ttr_sigma)
        downs.append((t, min(t + d, period)))
        t += d
    return np.array(downs).reshape(-1, 2)


def _union_length(intervals: np.ndarray) -> float:
    if len(intervals) == 0:
        return 0.0
    iv = intervals[np.argsort(intervals[:, 0])]
    total, (s, e) = 0.0, iv[0]
    for a, b in iv[1:]:
        if a > e:
            total += e - s
            s, e = a, b
        else:
            e = max(e, b)
    return total + (e - s)


def monte_carlo_series(
    models: Sequence[EquipmentModel], period: float = PERIOD_HOURS, runs: int = 2000, seed: int = 0
) -> dict:
    """직렬 공정의 구간 가용도 분포 (MIL-HDBK-338B 10.4.1.2 구간 가용도)."""
    rng = np.random.default_rng(seed)
    out = np.empty(runs)
    for r in range(runs):
        downs = [simulate_uptime(m, period, rng) for m in models]
        out[r] = 1 - _union_length(np.vstack(downs)) / period
    return {
        "mean": float(out.mean()),
        "p05": float(np.percentile(out, 5)),
        "p95": float(np.percentile(out, 95)),
        "mean_up_hours": float(out.mean() * period),
        "samples": out,
    }
