"""SPC · 공정 능력 화면용 계산 묶음 (docs/mockups/spc/README.md D안).

화면은 이 결과만 그린다. 계산 규칙:
- 부분군: 100타 간격으로 연속 5타 (sample_subgroups)
- 관리 한계: 기준 구간 부분군으로 정함(limits="baseline") 또는 전체(limits="all")
- Ppk: 선택한 기준 구간 측정값, 공차는 기준 B (config/press_line.yaml spec_B, 고정)
- Cwk: 기준 구간 부분군 내 σ(R̄/d2)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from core import capability as cap
from core import spc

N_SUB, STEP = 5, 100


def characteristic(m: pd.DataFrame, c: pd.Series, base: tuple[str, str], limits: str = "baseline") -> dict:
    x = m[c["column"]].to_numpy(float)
    dates = m["production_date"].to_numpy()
    days = sorted(m["production_date"].unique())
    idx, g = spc.sample_subgroups(x, N_SUB, STEP)
    sd = dates[idx]
    in_base_sub = (sd >= base[0]) & (sd <= base[1])
    ref = in_base_sub if limits == "baseline" else np.ones(len(sd), bool)
    xr = spc.xbar_r_from_baseline(g, ref)
    XL, RL = xr["Xbar"], xr["R"]
    viol = spc.check_rules(xr["means"], XL.center, XL.sigma)
    viol_r = spc.check_rules(xr["ranges"], RL.center, RL.sigma) if RL.sigma > 0 else []
    heat = spc.rule_counts(viol, list(sd))
    heat = [[d] + heat.get(d, [0] * 5) for d in days]

    in_base = (dates >= base[0]) & (dates <= base[1])
    xb = x[in_base]
    lsl, usl = float(c["lsl_B"]), float(c["usl_B"])
    ppk = cap.geometric_indices(xb, lsl, usl, "normal")
    w = cap.within_indices(xr["sigma_within"], xb.mean(), lsl, usl)
    daily = m.groupby("production_date")[c["column"]]
    d_ppk = [cap.geometric_indices(v.to_numpy(float), lsl, usl)["k_index"] for _, v in daily]
    base_days = [i for i, d in enumerate(days) if base[0] <= d <= base[1]]
    tr = cap.trend([d_ppk[i] for i in base_days])
    nm = cap.normality(x[::10])
    res = cap.resolution(xb)

    # 분포: 공차 ± 18 % 범위, 히스토그램 밀도·KDE·정규 곡선
    tl = usl - lsl
    v0, v1 = lsl - 0.18 * tl, usl + 0.18 * tl
    edges = np.linspace(v0, v1, 49)
    hist, _ = np.histogram(x, bins=edges)
    dens = hist / (len(x) * (edges[1] - edges[0]))
    grid = np.linspace(v0, v1, 240)
    rng = np.random.default_rng(0)
    smp = rng.choice(x, min(len(x), 20000), replace=False)
    kde = stats.gaussian_kde(smp)(grid) if np.ptp(smp) > 0 else np.zeros_like(grid)
    npdf = stats.norm.pdf(grid, x.mean(), x.std(ddof=1))

    return dict(
        id=c["characteristic_id"], name=c["name"], lsl=lsl, usl=usl, n=len(x),
        sub_idx=idx, sub_date=sd, in_base_sub=in_base_sub, means=xr["means"], ranges=xr["ranges"],
        X=XL, R=RL, viol=viol, viol_r=viol_r, heat=heat, days=days,
        ppk=ppk["k_index"], pp=ppk["index"], cwk=w["Cwk"], d_mean=daily.mean().to_list(), d_sd=daily.std().to_list(),
        d_ppk=d_ppk, trend=tr, normal=nm["normal_at_5pct"], skew=nm["skew"], kurt=nm["excess_kurtosis"],
        resolution=res, mean=float(x.mean()), median=float(np.median(x)),
        edges=edges, dens=dens, grid=grid, kde=kde, npdf=npdf,
    )


def relations(m: pd.DataFrame, n_points: int = 400) -> dict:
    """특성 사이 관계: 압력 1 ~ 가압 시간(단순 회귀), 압력 합계 ~ 압력 1 + 압력 2(다중 회귀)."""
    rng = np.random.default_rng(1)
    s = rng.choice(len(m), min(n_points, len(m)), replace=False)
    r1 = stats.linregress(m.press_time_ms, m.pressure_1)
    X = np.column_stack([m.pressure_1, m.pressure_2, np.ones(len(m))])
    coef, *_ = np.linalg.lstsq(X, m.pressure_5, rcond=None)
    pred = X @ coef
    r2 = 1 - ((m.pressure_5 - pred) ** 2).sum() / ((m.pressure_5 - m.pressure_5.mean()) ** 2).sum()
    return dict(
        p1=dict(x=m.press_time_ms.iloc[s].to_numpy(), y=m.pressure_1.iloc[s].to_numpy(), slope=r1.slope, icpt=r1.intercept, r2=r1.rvalue ** 2),
        p5=dict(x=(m.pressure_1 + m.pressure_2).iloc[s].to_numpy(), y=m.pressure_5.iloc[s].to_numpy(), b1=coef[0], b2=coef[1], b0=coef[2], r2=float(r2)),
    )


def quality(q: pd.DataFrame) -> dict:
    qq = q.dropna(subset=["produced_qty"]).groupby("production_date").agg(d=("defect_count", "sum"), n=("produced_qty", "first")).reset_index()
    pc = spc.p_chart(qq.d, qq.n)
    piv = q.pivot_table(index="production_date", columns="defect_name", values="defect_count", aggfunc="sum").fillna(0)
    return dict(dates=qq.production_date.to_list(), p=pc["p"] * 100, cl=pc["center"] * 100, ucl=pc["ucl"] * 100,
                by_type=q.groupby("defect_name").defect_count.sum().sort_values(ascending=False).to_dict(),
                heat_days=piv.index.to_list(), heat_cols=piv.columns.to_list(), heat=piv.to_numpy().T)
