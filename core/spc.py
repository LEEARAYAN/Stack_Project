"""관리도와 안정성 판정 (AIAG-VDA SPC 매뉴얼, docs/references/fmea-criteria.md 6.2).

판정 규칙 (위치 차트와 산포 차트에 똑같이 적용):
1. 1점이 ±3σ 밖
2. 연속 3점 가운데 2점이 같은 쪽 ±2σ 밖
3. 연속 5점 가운데 4점이 같은 쪽 ±1σ 밖
4. 연속 9점이 중심선 한쪽
5. 연속 15점이 ±1σ 안
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

# 관리도 계수 (부분군 크기 n = 2~10)
D2 = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704, 8: 2.847, 9: 2.970, 10: 3.078}
D3 = {2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0, 6: 0.0, 7: 0.076, 8: 0.136, 9: 0.184, 10: 0.223}
D4 = {2: 3.267, 3: 2.574, 4: 2.282, 5: 2.114, 6: 2.004, 7: 1.924, 8: 1.864, 9: 1.816, 10: 1.777}
A2 = {2: 1.880, 3: 1.023, 4: 0.729, 5: 0.577, 6: 0.483, 7: 0.419, 8: 0.373, 9: 0.337, 10: 0.308}


def c4(n: int) -> float:
    return math.sqrt(2 / (n - 1)) * math.exp(math.lgamma(n / 2) - math.lgamma((n - 1) / 2))


@dataclass
class Limits:
    center: float
    lcl: float
    ucl: float

    @property
    def sigma(self) -> float:
        return (self.ucl - self.center) / 3


def imr(x: Sequence[float]) -> dict:
    """개별값·이동 범위 관리도. 공정 σ = MR̄ / d2(2)."""
    x = np.asarray(x, float)
    mr = np.abs(np.diff(x))
    mr_bar = mr.mean()
    sigma = mr_bar / D2[2]
    xbar = x.mean()
    return {
        "I": Limits(xbar, xbar - 3 * sigma, xbar + 3 * sigma),
        "MR": Limits(mr_bar, 0.0, D4[2] * mr_bar),
        "mr": mr,
        "sigma_within": sigma,
    }


def xbar_r(subgroups: Sequence[Sequence[float]]) -> dict:
    g = np.asarray(subgroups, float)
    n = g.shape[1]
    means, ranges = g.mean(axis=1), np.ptp(g, axis=1)
    xbb, rbar = means.mean(), ranges.mean()
    return {
        "Xbar": Limits(xbb, xbb - A2[n] * rbar, xbb + A2[n] * rbar),
        "R": Limits(rbar, D3[n] * rbar, D4[n] * rbar),
        "means": means,
        "ranges": ranges,
        "sigma_within": rbar / D2[n],
    }


def sample_subgroups(x: Sequence[float], n: int = 5, step: int = 100) -> tuple[np.ndarray, np.ndarray]:
    """연속 측정값에서 step 간격마다 연속 n개를 부분군으로 뽑는다. (시작 위치, 부분군 배열)"""
    x = np.asarray(x, float)
    idx = np.arange(0, len(x) - n + 1, step)
    return idx, np.stack([x[i:i + n] for i in idx])


def xbar_r_from_baseline(subgroups: Sequence[Sequence[float]], baseline: Sequence[bool]) -> dict:
    """관리 한계를 기준 구간 부분군으로만 정하고(1단계), 모든 부분군을 그 한계로 판정한다(2단계)."""
    g = np.asarray(subgroups, float)
    b = np.asarray(baseline, bool)
    if not b.any():
        raise ValueError("기준 구간에 부분군이 없다")
    ref = xbar_r(g[b])
    return {**ref, "means": g.mean(axis=1), "ranges": np.ptp(g, axis=1)}


def rule_counts(violations: list[dict], labels: Sequence, n_rules: int = 5) -> dict:
    """위반 목록을 라벨(예: 날짜)별·규칙별로 센다. {라벨: [R1, …, R5]}"""
    out = {lab: [0] * n_rules for lab in dict.fromkeys(labels)}
    for v in violations:
        out[labels[v["index"]]][v["rule"] - 1] += 1
    return out


def p_chart(defectives: Sequence[float], sizes: Sequence[float]) -> dict:
    """불량률 관리도. 부분군 크기가 달라 한계선도 점마다 다르다."""
    d, n = np.asarray(defectives, float), np.asarray(sizes, float)
    pbar = d.sum() / n.sum()
    se = np.sqrt(pbar * (1 - pbar) / n)
    return {"p": d / n, "center": pbar, "lcl": np.clip(pbar - 3 * se, 0, None), "ucl": pbar + 3 * se}


def check_rules(values: Sequence[float], center: float, sigma: float) -> list[dict]:
    """Rule 1~5 위반 목록. index는 위반이 확정된 점의 위치(0부터)."""
    z = (np.asarray(values, float) - center) / sigma
    out: list[dict] = []

    def add(rule, i):
        out.append({"rule": rule, "index": int(i)})

    for i in range(len(z)):
        if abs(z[i]) > 3:
            add(1, i)
        if i >= 2:
            w = z[i - 2 : i + 1]
            if (w > 2).sum() >= 2 or (w < -2).sum() >= 2:
                add(2, i)
        if i >= 4:
            w = z[i - 4 : i + 1]
            if (w > 1).sum() >= 4 or (w < -1).sum() >= 4:
                add(3, i)
        if i >= 8:
            w = z[i - 8 : i + 1]
            if (w > 0).all() or (w < 0).all():
                add(4, i)
        if i >= 14:
            w = z[i - 14 : i + 1]
            if (np.abs(w) < 1).all():
                add(5, i)
    return out


def ewma(x: Sequence[float], target: float, sigma: float, lam: float = 0.2, L: float = 3.0) -> dict:
    x = np.asarray(x, float)
    z = np.empty_like(x)
    prev = target
    for i, v in enumerate(x):
        prev = lam * v + (1 - lam) * prev
        z[i] = prev
    k = np.arange(1, len(x) + 1)
    w = L * sigma * np.sqrt(lam / (2 - lam) * (1 - (1 - lam) ** (2 * k)))
    return {"z": z, "lcl": target - w, "ucl": target + w, "signal": (z < target - w) | (z > target + w)}


def cusum(x: Sequence[float], target: float, sigma: float, k: float = 0.5, h: float = 5.0) -> dict:
    """표 형식 CUSUM (k, h는 σ 단위)."""
    x = np.asarray(x, float)
    cp, cm = np.zeros(len(x)), np.zeros(len(x))
    hi = lo = 0.0
    for i, v in enumerate(x):
        hi = max(0.0, hi + (v - target) / sigma - k)
        lo = max(0.0, lo - (v - target) / sigma - k)
        cp[i], cm[i] = hi, lo
    return {"c_plus": cp, "c_minus": cm, "signal": (cp > h) | (cm > h)}
