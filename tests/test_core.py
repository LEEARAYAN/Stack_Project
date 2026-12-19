"""계산 모듈 검증. 기대값은 식에서 손으로 계산한 값이다."""
import math

import numpy as np
import pytest
from scipy import stats

from core import bayes, capability, fmeca, maintainability as mnt, pfmea, ram, spc


# ------------------------------------------------------------ RAM
def test_availability_formulas():
    assert ram.inherent_availability(100, 1) == pytest.approx(100 / 101)
    assert ram.operational_availability(90, 10) == pytest.approx(0.9)
    assert ram.iso22400_availability(450, 500) == pytest.approx(0.9)
    assert ram.expected_hours(0.99)["down_hours"] == pytest.approx(87.6)


def test_rbd():
    assert ram.series([0.9, 0.9]) == pytest.approx(0.81)
    assert ram.parallel([0.9, 0.9]) == pytest.approx(0.99)
    assert ram.k_out_of_n(2, [0.9, 0.9, 0.9]) == pytest.approx(3 * 0.81 * 0.1 + 0.729)
    assert ram.k_out_of_n(1, [0.8, 0.7]) == pytest.approx(ram.parallel([0.8, 0.7]))


def test_weibull_mean_roundtrip():
    eta = ram.weibull_eta_from_mean(1000, 2.0)
    assert ram.weibull_mean(eta, 2.0) == pytest.approx(1000)
    assert ram.reliability_weibull(eta, eta, 2.0) == pytest.approx(math.exp(-1))


def test_metrics_from_records():
    m = ram.metrics_from_records([2, 4], [1, 2], [0.5, 0.5], [0, 1], [1], period=1000)
    assert m.operating_hours == 993
    assert m.mtbf == pytest.approx(496.5)
    assert m.mttr == 3 and m.macmt == 1.5
    assert m.mtbm == pytest.approx(331)
    assert m.mdt == pytest.approx(7 / 3)
    assert m.operational == pytest.approx(0.993)      # 정비 사건만 있으면 Ao = 관측 가동률
    assert m.inherent > m.asymptotic                  # 지연을 빼면 가용도가 높다


def test_monte_carlo_matches_analytic():
    """지수 고장·고정에 가까운 복구 시간이면 A ≈ MTBF / (MTBF + MTTR)."""
    m = ram.EquipmentModel(mtbf=200, beta=1.0, ttr_median=10, ttr_sigma=0.01)
    res = ram.monte_carlo_series([m], period=8760, runs=400, seed=1)
    assert res["mean"] == pytest.approx(200 / 210, abs=0.005)


# ------------------------------------------------------------ 정비도
def test_restoration_composition():
    rec = {"detection": 0.1, "admin_delay": 0.5, "logistic_delay": 2, "diagnosis": 1, "access": 0.3,
           "replace": 0.6, "reassemble": 0.3, "adjust_test": 0.8}
    assert mnt.active_time(rec) == pytest.approx(3.0)
    assert mnt.restoration_time(rec) == pytest.approx(5.6)


def test_predicted_mttr():
    assert mnt.predicted_mttr([0.001, 0.003], [2, 1]) == pytest.approx((0.002 + 0.003) / 0.004)


def test_lognormal_fit():
    x = stats.lognorm.rvs(0.5, scale=2.0, size=20000, random_state=3)
    f = mnt.lognormal_fit(x)
    assert f["median"] == pytest.approx(2.0, rel=0.02)
    assert f["mean"] == pytest.approx(2.0 * math.exp(0.125), rel=0.02)


# ------------------------------------------------------------ 베이지안·와이블
def test_gamma_update():
    a, b = bayes.prior_from_mtbf(1000, 2)
    r = bayes.gamma_update(a, b, n=3, T=2000)
    assert r["lambda"] == pytest.approx(5 / 4000)
    assert r["lambda_lo"] < r["lambda"] < r["lambda_hi"]


def test_weibull_mle_recovers_parameters():
    t = stats.weibull_min.rvs(2.0, scale=500, size=3000, random_state=7)
    r = bayes.weibull_mle(t)
    assert r["beta"] == pytest.approx(2.0, rel=0.05)
    assert r["eta"] == pytest.approx(500, rel=0.03)


def test_weibull_mle_with_censoring():
    rng = np.random.default_rng(11)
    t = 500 * rng.weibull(1.5, 4000)
    cens = t > 700
    r = bayes.weibull_mle(np.minimum(t, 700), cens)
    assert r["beta"] == pytest.approx(1.5, rel=0.06)


# ------------------------------------------------------------ FMECA
def test_mode_criticality():
    assert fmeca.mode_criticality(1.0, 0.5, 1e-3, 8760) == pytest.approx(4.38)
    with pytest.raises(ValueError):
        fmeca.mode_criticality(1.2, 0.5, 1e-3, 8760)


def test_item_criticality_and_alpha():
    modes = [{"equipment_id": "E1", "severity_cat": "II", "cm": 1.0, "alpha": 0.6},
             {"equipment_id": "E1", "severity_cat": "II", "cm": 0.5, "alpha": 0.4}]
    assert fmeca.item_criticality(modes)[("E1", "II")] == 1.5
    assert fmeca.check_alpha(modes) == {"E1": True}


def test_risk_assessment_code():
    assert fmeca.risk_assessment_code(1, "A") == "High"
    assert fmeca.risk_assessment_code(3, "D") == "Medium"
    assert fmeca.risk_assessment_code(4, "E") == "Low"
    assert fmeca.risk_assessment_code(2, "F") == "Eliminated"


# ------------------------------------------------------------ P-FMEA
@pytest.mark.parametrize("s,o,d,ap", [
    (10, 8, 1, "H"), (9, 4, 1, "M"), (9, 2, 5, "M"), (9, 1, 10, "L"),
    (7, 6, 1, "M"), (7, 2, 7, "M"), (8, 4, 3, "M"),
    (5, 8, 3, "M"), (5, 6, 1, "L"), (6, 4, 7, "M"),
    (3, 8, 8, "M"), (2, 6, 10, "L"), (1, 10, 10, "L"),
])
def test_action_priority(s, o, d, ap):
    assert pfmea.action_priority(s, o, d) == ap


def test_action_priority_input_check():
    with pytest.raises(ValueError):
        pfmea.action_priority(11, 5, 5)


def test_characteristic_class():
    assert pfmea.characteristic_class("H", 9) == "Critical"
    assert pfmea.characteristic_class("H", 8) == "Major"
    assert pfmea.characteristic_class("M", 10) == "Minor"
    assert pfmea.characteristic_class("L", 2) == "Others"


def test_occurrence_rule():
    assert pfmea.occurrence_allowed("behavioral", 8)
    assert not pfmea.occurrence_allowed("best_practice", 6)


# ------------------------------------------------------------ SPC
def test_imr_limits():
    x = [10, 12, 11, 13, 12]
    r = spc.imr(x)
    mr_bar = (2 + 1 + 2 + 1) / 4
    assert r["I"].center == pytest.approx(11.6)
    assert r["I"].ucl == pytest.approx(11.6 + 3 * mr_bar / 1.128)
    assert r["MR"].ucl == pytest.approx(3.267 * mr_bar)


def test_xbar_r_limits():
    g = [[1, 2, 3], [2, 3, 4], [3, 4, 5]]
    r = spc.xbar_r(g)
    assert r["Xbar"].center == pytest.approx(3)
    assert r["Xbar"].ucl == pytest.approx(3 + 1.023 * 2)
    assert r["sigma_within"] == pytest.approx(2 / 1.693)


def test_c4():
    assert spc.c4(5) == pytest.approx(0.9400, abs=1e-4)


def test_p_chart():
    r = spc.p_chart([5, 10], [100, 100])
    assert r["center"] == pytest.approx(0.075)


@pytest.mark.parametrize("seq,rule", [
    ([0] * 5 + [3.5], 1),
    ([0, 2.5, 0, 2.5], 2),
    ([0, 1.5, 1.5, 0.5, 1.5, 1.5], 3),
    ([0.5] * 9, 4),
    ([0.2, -0.2] * 8, 5),
])
def test_rules(seq, rule):
    hits = {v["rule"] for v in spc.check_rules(seq, 0.0, 1.0)}
    assert rule in hits


def test_rules_no_false_alarm_on_mixed_data():
    seq = [0.5, -1.5, 1.2, -0.3, 1.8, -1.1, 0.4, -2.2, 1.3, -0.6, 2.1, -1.4, 0.9, -1.7, 1.6]
    assert spc.check_rules(seq, 0.0, 1.0) == []


def test_ewma_cusum_detect_shift():
    x = [0.0] * 20 + [1.5] * 20
    assert spc.ewma(x, 0.0, 1.0)["signal"][20:].any()
    assert spc.cusum(x, 0.0, 1.0)["signal"][20:].any()
    assert not spc.cusum(x, 0.0, 1.0)["signal"][:20].any()


# ------------------------------------------------------------ 공정 능력
def test_geometric_equals_normal_formula():
    x = stats.norm.ppf(np.linspace(0.0005, 0.9995, 2001), loc=10, scale=1)
    r = capability.geometric_indices(x, 7, 13, "normal")
    s = x.std(ddof=1)
    assert r["index"] == pytest.approx(6 / (6 * s))
    assert r["k_index"] == pytest.approx(3 / (3 * s))


def test_off_center_k_index():
    x = stats.norm.ppf(np.linspace(0.0005, 0.9995, 2001), loc=11, scale=1)
    r = capability.geometric_indices(x, 7, 13, "normal")
    assert r["k_index"] == pytest.approx(2 / (3 * x.std(ddof=1)))


def test_one_sided_spec():
    x = stats.norm.ppf(np.linspace(0.001, 0.999, 999), loc=5, scale=1)
    r = capability.geometric_indices(x, None, 11, "normal")
    assert math.isnan(r["index"]) and r["k_index"] > 1.9


def test_index_name_and_judge():
    assert capability.index_name("machine", None) == ("Pm", "Pmk")
    assert capability.index_name("process", True) == ("Cp", "Cpk")
    assert capability.index_name("process", False) == ("Pp", "Ppk")
    targets = {"Major": {"machine": [2.0, 1.67], "preliminary": [1.67, 1.33], "production": [1.33, 1.33]}}
    assert capability.judge(1.4, "Major", "production", targets)["pass"]
    assert not capability.judge(1.4, "Major", "machine", targets)["pass"]


def test_within_indices():
    r = capability.within_indices(1.0, 10, 7, 13)
    assert r["Cw"] == pytest.approx(1.0) and r["Cwk"] == pytest.approx(1.0)
