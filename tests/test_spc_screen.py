"""SPC 화면 구현용 core 함수 시험 (docs/test-plan.md 「SPC 화면」 항목)."""
import warnings

import numpy as np
import pytest

from core import capability as cap
from core import data, spc

HAS_DATA = (data.PROCESSED / "manifest.csv").exists()


def test_sample_subgroups_shape():
    idx, g = spc.sample_subgroups(np.arange(1000), n=5, step=100)
    assert list(idx) == list(range(0, 1000, 100))
    assert g.shape == (10, 5) and g[1, 0] == 100 and g[1, 4] == 104


def test_xbar_r_from_baseline_uses_only_baseline():
    rng = np.random.default_rng(0)
    g = rng.normal(0, 1, (40, 5))
    g[:10] += 6  # 이전 구간 이동
    base = np.r_[np.zeros(10, bool), np.ones(30, bool)]
    r = spc.xbar_r_from_baseline(g, base)
    ref = spc.xbar_r(g[base])
    assert r["Xbar"].center == pytest.approx(ref["Xbar"].center)
    assert r["Xbar"].ucl == pytest.approx(ref["Xbar"].ucl)
    assert len(r["means"]) == 40  # 판정은 전체 부분군


def test_xbar_r_from_baseline_empty_raises():
    with pytest.raises(ValueError):
        spc.xbar_r_from_baseline(np.ones((3, 5)), [False] * 3)


def test_rule_counts():
    viol = [{"rule": 1, "index": 0}, {"rule": 1, "index": 2}, {"rule": 3, "index": 2}]
    out = spc.rule_counts(viol, ["a", "a", "b"])
    assert out == {"a": [1, 0, 0, 0, 0], "b": [1, 0, 1, 0, 0]}


def test_trend_declining_and_flat():
    down = cap.trend([3.0 - 0.1 * i for i in range(12)])
    assert down["slope"] == pytest.approx(-0.1) and down["declining"]
    flat = cap.trend([1.0, 1.02] * 6)  # 오르내림만 있고 추세 없음
    assert not flat["declining"] and flat["pvalue"] > 0.05
    assert np.isnan(cap.trend([1, 2])["slope"])


def test_resolution():
    coarse = cap.resolution(np.r_[np.full(50, 267.0), np.full(50, 269.0)])
    assert coarse["n_unique"] == 2 and coarse["warn"]
    fine = cap.resolution(np.round(np.random.default_rng(2).normal(550, 0.6, 2000), 1))
    assert not fine["warn"]


def test_normality_no_future_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        r = cap.normality(np.random.default_rng(3).normal(size=500))
    assert 0 <= r["pvalue"] <= 1 and r["normal_at_5pct"]


@pytest.mark.skipif(not HAS_DATA, reason="데이터셋 없음")
def test_baseline_ppk_close_to_one():
    """기준 B(2판) = 기준 구간 평균 ± 3σ → 기준 구간 Ppk ≈ 1 (공차 반올림 허용)."""
    from core import spc_analysis as A
    m, ch = data.load("press_measurement"), data.load("characteristic")
    base = tuple(str(v) for v in data.config("press_line")["baseline"])
    for _, c in ch.iterrows():
        r = A.characteristic(m, c, base)
        assert 0.9 <= r["ppk"] <= 1.05, (c["characteristic_id"], r["ppk"])
        assert len(r["heat"]) == len(r["days"])


@pytest.mark.skipif(not HAS_DATA, reason="데이터셋 없음")
def test_relations_regression():
    from core import spc_analysis as A
    rel = A.relations(data.load("press_measurement"))
    assert rel["p1"]["slope"] == pytest.approx(0.4987, abs=1e-3) and rel["p1"]["r2"] > 0.99
    assert rel["p5"]["b1"] == pytest.approx(1.0, abs=0.01) and rel["p5"]["b2"] == pytest.approx(1.0, abs=0.01)
