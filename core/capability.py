"""공정 능력 지수 (AIAG-VDA SPC 매뉴얼 1판 7~9장, system-design.md 3.7).

- Pm·Pmk, Pp·Ppk, Cp·Cpk: 같은 식(전체 변동). 이름은 데이터 조건과 안정성 판정으로 정한다.
- Cw·Cwk: 부분군 내 표준편차로 계산 (참고).
- 일반 기하 방법: 지수 = (USL − LSL) / (X99.865 − X0.135),
  k 지수 = min((USL − X50) / (X99.865 − X50), (X50 − LSL) / (X50 − X0.135)).
  정규 분포면 평균 ± 3s 식과 같아진다.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy import stats

P_LO, P_HI = 0.00135, 0.99865


def _quantiles(x: np.ndarray, method: str) -> tuple[float, float, float]:
    if method == "normal":
        m, s = x.mean(), x.std(ddof=1)
        return m - 3 * s, m, m + 3 * s
    if method == "empirical":
        lo, mid, hi = np.quantile(x, [P_LO, 0.5, P_HI])
        return float(lo), float(mid), float(hi)
    dist = getattr(stats, method)  # scipy 분포 이름 (예: "johnsonsu", "lognorm")
    params = dist.fit(x)
    lo, mid, hi = dist.ppf([P_LO, 0.5, P_HI], *params)
    return float(lo), float(mid), float(hi)


def geometric_indices(x: Sequence[float], lsl: float | None, usl: float | None, method: str = "normal") -> dict:
    """일반 기하 방법. 한쪽 규격이면 index는 nan, k 지수만 그쪽으로 계산한다."""
    x = np.asarray(x, float)
    lo, mid, hi = _quantiles(x, method)
    index = (usl - lsl) / (hi - lo) if lsl is not None and usl is not None else float("nan")
    ks = []
    if usl is not None:
        ks.append((usl - mid) / (hi - mid))
    if lsl is not None:
        ks.append((mid - lsl) / (mid - lo))
    return {"index": float(index), "k_index": float(min(ks)), "q_lo": lo, "q50": mid, "q_hi": hi, "method": method, "n": len(x)}


def within_indices(sigma_within: float, mean: float, lsl: float, usl: float) -> dict:
    """Cw·Cwk (부분군 내 σ = R̄/d2 또는 s̄/c4)."""
    return {
        "Cw": (usl - lsl) / (6 * sigma_within),
        "Cwk": min(usl - mean, mean - lsl) / (3 * sigma_within),
    }


def index_name(stage: str, stable: bool | None) -> tuple[str, str]:
    """stage: machine(장비 승인) / process. 안정성 요건을 충족해야 Cp·Cpk로 보고한다."""
    if stage == "machine":
        return "Pm", "Pmk"
    return ("Cp", "Cpk") if stable else ("Pp", "Ppk")


def judge(k_value: float, characteristic_class: str, stage: str, targets: dict) -> dict:
    """특성 등급별 목표값과 비교. targets = config/profiles/general.yaml capability_targets."""
    key = {"machine": "machine", "preliminary": "preliminary"}.get(stage, "production")
    target = targets[characteristic_class][key][1]
    return {"target": target, "pass": bool(k_value >= target)}


def normality(x: Sequence[float]) -> dict:
    """정규성 검정. 표본이 크면 앤더슨-달링 통계량만 참고한다.

    SciPy 1.17부터 p-값 계산 방법을 직접 고르게 바뀌어 method="interpolate"(미리 계산한 표 보간)를 쓴다.
    """
    x = np.asarray(x, float)
    ad = stats.anderson(x, dist="norm", method="interpolate")
    return {
        "anderson_stat": float(ad.statistic),
        "pvalue": float(ad.pvalue),
        "normal_at_5pct": bool(ad.pvalue > 0.05),
        "skew": float(stats.skew(x)),
        "excess_kurtosis": float(stats.kurtosis(x)),
    }


def trend(values: Sequence[float]) -> dict:
    """순번에 대한 단순 선형 회귀. 기울기 < 0이고 p < 0.05이면 '능력 저하 추세'.

    근거와 해석: docs/statistics-methods.md 3.2.
    """
    y = np.asarray(values, float)
    if len(y) < 3:
        return {"slope": float("nan"), "pvalue": float("nan"), "r2": float("nan"), "declining": False}
    r = stats.linregress(np.arange(len(y)), y)
    return {"slope": float(r.slope), "pvalue": float(r.pvalue), "r2": float(r.rvalue ** 2),
            "declining": bool(r.slope < 0 and r.pvalue < 0.05)}


def resolution(x: Sequence[float]) -> dict:
    """측정 분해능 점검. 값 종류가 적거나 분해능이 표준편차의 1/2보다 크면 경고.

    판정선은 이 프로젝트 기준이다(AIAG MSA의 구별 범주 수 ndc ≥ 5 취지를 단순화). 근거: statistics-methods.md 7장.
    """
    x = np.asarray(x, float)
    u = np.unique(x)
    step = float(np.min(np.diff(u))) if len(u) > 1 else float("nan")
    sd = float(x.std(ddof=1)) if len(x) > 1 else float("nan")
    ratio = step / sd if sd > 0 else float("inf")
    return {"n_unique": int(len(u)), "step": step, "step_over_sd": ratio, "warn": bool(len(u) < 5 or ratio > 0.5)}
