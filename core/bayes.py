"""고장률 재계산 (system-design.md 3.6).

- 감마 사전 분포 Gamma(a, b) + 운용 시간 T 동안 고장 n건 → 사후 Gamma(a + n, b + T)
- 고장이 충분히 쌓이면 와이블 최우추정 (오른쪽 중도 절단 포함)
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from scipy import optimize, stats


def prior_from_mtbf(mtbf: float, equivalent_failures: float = 2.0) -> tuple[float, float]:
    """설계값 MTBF를 '가상의 고장 a건, 운용 시간 b'로 표현한 사전 분포."""
    return equivalent_failures, equivalent_failures * mtbf


def gamma_update(a: float, b: float, n: int, T: float, cred: float = 0.90) -> dict:
    a2, b2 = a + n, b + T
    lo, hi = stats.gamma.ppf([(1 - cred) / 2, (1 + cred) / 2], a2, scale=1 / b2)
    lam = a2 / b2
    return {"a": a2, "b": b2, "lambda": lam, "mtbf": 1 / lam,
            "lambda_lo": float(lo), "lambda_hi": float(hi), "credibility": cred}


def weibull_mle(times: Sequence[float], censored: Sequence[bool] | None = None) -> dict:
    """와이블 최우추정. censored=True는 그 시점까지 고장 나지 않은 기록이다."""
    t = np.asarray(times, float)
    c = np.zeros(len(t), bool) if censored is None else np.asarray(censored, bool)
    f = ~c
    if f.sum() < 2:
        raise ValueError("고장 기록이 2건 이상 필요하다")

    def nll(p):
        beta, eta = math.exp(p[0]), math.exp(p[1])
        z = (t / eta) ** beta
        ll = np.sum(np.log(beta / eta) + (beta - 1) * np.log(t[f] / eta)) - z.sum()
        return -ll

    x0 = [0.0, math.log(t.mean())]
    res = optimize.minimize(nll, x0, method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 5000})
    beta, eta = math.exp(res.x[0]), math.exp(res.x[1])
    return {"beta": beta, "eta": eta, "mean": eta * math.gamma(1 + 1 / beta), "n_failures": int(f.sum())}
