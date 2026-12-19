"""장비 구성표(LCN) 계산 시험 (설계서 4.2절)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import data, lcn  # noqa: E402

SMALL = {
    "spm": 30, "quality": "Commercial", "env": "GF",
    "parts": [
        {"lcn": "X", "name": "장비", "qty": 1},
        {"lcn": "XAA", "name": "조립", "qty": 2},
        {"lcn": "XAA01", "name": "베어링", "ref": "Bearing,Roller", "method": "NPRD", "qty": 3, "lam0": 20, "unit": "h"},
        {"lcn": "XAA02", "name": "밸브", "ref": "Valve,Solenoid", "method": "NPRD", "qty": 1, "lam0": 0.1, "unit": "c", "wear": "시험"},
        {"lcn": "XAB", "name": "전동기", "ref": "Motor,Electric", "method": "NPRD", "qty": 1, "lam0": 25, "unit": "h", "duty": 0.5},
    ],
}


def test_level_and_parent():
    assert (lcn.level("P"), lcn.level("PAB"), lcn.level("PAB01")) == (1, 2, 3)
    assert (lcn.parent("PAB01"), lcn.parent("PAB"), lcn.parent("P")) == ("PAB", "P", "")


def test_rollup_hand_calc():
    t = lcn.rollup(lcn.build_table(SMALL), SMALL["spm"]).set_index("lcn")
    # 베어링: 20 / 10⁶, 누적 수량 2 × 3 = 6 → 120 / 10⁶
    assert t.loc["XAA01", "cum_qty"] == 6
    assert t.loc["XAA01", "lambda_contrib"] == pytest.approx(120e-6)
    # 밸브(횟수형): 0.1 × 30 × 60 / 10⁶ = 180 / 10⁶, 누적 수량 2 → 360 / 10⁶
    assert t.loc["XAA02", "lambda_contrib"] == pytest.approx(360e-6)
    # 전동기: 25 × 0.5 = 12.5 / 10⁶
    assert t.loc["X", "lambda_total"] == pytest.approx((120 + 360 + 12.5) * 1e-6)
    assert t.loc["XAA", "share"] == pytest.approx(480 / 492.5)
    p = lcn.equipment_prior(t.reset_index(), {"EQ-X": "X"}).iloc[0]
    assert p.prior_mtbf == pytest.approx(1e6 / 492.5)


@pytest.mark.parametrize("bad", [
    {"lcn": "XAA03", "name": "고장률 없음", "qty": 1},
    {"lcn": "XAC01", "name": "상위 없음", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA0", "name": "길이 오류", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA02", "name": "중복", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA03", "name": "출처 없음", "ref": "Pin", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA03", "name": "Category 없음", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA03", "name": "변환 계수 없는 환경", "ref": "Pin", "method": "NPRD", "data_env": "SF", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAA03", "name": "보정 계수 금지", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h", "factor": 2},
    {"lcn": "XAA03", "name": "자료집 + NSWC", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h", "nswc": {"model": "fixed", "value": 1}},
    {"lcn": "XAA03", "name": "NSWC + 자료집 값", "method": "NSWC-11", "qty": 1, "lam0": 1, "nswc": {"model": "fixed", "value": 1}},
    {"lcn": "XAA03", "name": "NSWC 입력 없음", "ref": "Pin", "method": "NSWC-11", "qty": 1},
    {"lcn": "XAI", "name": "조립체에 I", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "X01", "name": "조립체가 숫자", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAAO1", "name": "부품에 O", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
    {"lcn": "XAAA0", "name": "부품 A0", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
])
def test_validate_rejects(bad):
    with pytest.raises(ValueError):
        lcn.build_table({**SMALL, "parts": SMALL["parts"] + [bad]})


def test_press_line_config():
    cfg = data.config("press_line_lcn")
    t = lcn.rollup(lcn.build_table(cfg), cfg["spm"])
    pr = lcn.equipment_prior(t, cfg["equipment"]).set_index("equipment_id")
    assert set(pr.index) == {"EQ-UNC", "EQ-LEV", "EQ-FED", "EQ-PRS", "EQ-DIE"}
    # 가정: 핸드북 사전값은 고장 데이터 생성용 MTBF보다 낙관적(길다)
    syn = {e["id"]: e["true_mtbf"] for e in data.config("synthetic")["equipment"]}
    for eq, row in pr.iterrows():
        assert 1.0 < row.prior_mtbf / syn[eq] < 3.0, eq
    # 레벨 2 조립 비율 합 = 1
    assert t[t.level == 2].groupby(t.lcn.str[0]).share.sum().round(9).eq(1).all()
    # 연결한 FMECA 고장 모드가 실제로 있다
    modes = {m["id"] for m in data.config("press_line_fmea")["fmeca_modes"]}
    assert set(t["mode"].dropna()) - {""} <= modes


def test_lcn_numbering_accepts_letter_parts():
    for x in ("PZZ", "PAB00", "PAB99", "PABA1", "PABZ9"):
        lcn.check_lcn(x)


def _one(**kw):
    part = {"lcn": "XAA", "name": "부품", "ref": "Bearing,Roller", "method": "NPRD", "qty": 1, "lam0": 10, "unit": "h", **kw}
    part = {k: v for k, v in part.items() if v not in (None, "")}   # None·빈칸은 넣지 않은 것으로 본다
    cfg = {"spm": 30, "quality": "Commercial", "env": "GF", "parts": [{"lcn": "X", "name": "장비", "qty": 1}, part]}
    return lcn.rollup(lcn.build_table(cfg), 30).set_index("lcn").loc["XAA"]


def test_environment_and_quality_conversion():
    # 338B 표 10.3-3: GB → GF는 MTBF × 0.5 → 고장률 ÷ 0.5 = 20
    r = _one(data_env="GB")
    assert r.env_factor == 0.5 and r.lambda_h == pytest.approx(20e-6)
    assert "GB→GF 0.5" in r.basis
    # GM → GF는 MTBF × 2.5 → 고장률 4
    assert _one(data_env="GM").lambda_h == pytest.approx(4e-6)
    # 338B 표 10.3-2: Military → Commercial은 MTBF × 0.3
    assert _one(data_quality="Military").lambda_h == pytest.approx(10e-6 / 0.3)
    # 같은 환경·품질이면 계수 1, 근거에 변환 문구 없음
    r = _one()
    assert r.env_factor == 1 and "338B" not in r.basis and r.category == "Bearing" and r.subcategory == "Roller"


def test_nswc_bearing_hand_calc():
    n = {"model": "bearing", "eq": "7-4", "kind": "roller", "n_rpm": 100, "load_ratio": 0.5, "reliability_pct": 90,
         "visc_ratio": 1.0, "water_pct": 0, "temp_c": 50, "service": "moderate", "contamination": "normal", "dia_mm": 80}
    lam, steps = lcn.nswc_lambda(n)
    l10 = 1e6 / 6000 * 2 ** 3.3          # 식 7-2
    assert lam == pytest.approx(1e6 / l10 * 1.0 * 1.3 * 1.8, rel=1e-3)   # CR(90 %) ≈ 1(식 반올림), CSF 1.3, CC 1.8
    assert [s for s, _, _ in steps] == ["λBE,B", "CR", "Cν", "CCW", "Ct", "CSF", "CC"]
    # 신뢰도 50 %(L50)는 표 7-2의 0.29
    assert lcn.nswc_lambda({**n, "reliability_pct": 50})[0] / lam == pytest.approx(0.29, abs=0.01)
    r = _one(method="NSWC-11", lam0=None, unit="", nswc=n)
    assert r.lambda_h == pytest.approx(lam * 1e-6) and "CSF 1.3" in r.basis


def test_plausibility_check():
    # 나사(체결 부품) MTBF 10 h는 비현실 → 검토 필요
    assert _one(ref="Fasteners and Hardware,Screw", lam0=1e5).check.startswith("검토 필요")
    # 일반 부품 1년 미만이고 마모 사유 없음 → 검토 필요, 사유 있으면 마모 부품
    assert _one(lam0=500).check.startswith("검토 필요")
    assert _one(lam0=500, wear="라이닝 마모").check.startswith("마모 부품")
    assert _one().check == "정상"


def test_press_line_evidence():
    cfg = data.config("press_line_lcn")
    t = lcn.rollup(lcn.build_table(cfg), cfg["spm"])
    leaf = t[t.method != ""]
    assert set(leaf.method) == {"NPRD", "EPRD", "NSWC-11"}
    assert (leaf.basis != "").all() and (leaf.check != "").all()
    # 환경이 다른 자료는 모두 계수가 붙었다
    other = leaf[(leaf.method != "NSWC-11") & (leaf.data_env != leaf.env)]
    assert len(other) and (other.env_factor != 1).all()


def test_ram_maint_flags_inherit():
    cfg = {"spm": 30, "quality": "Commercial", "env": "GF", "parts": [
        {"lcn": "X", "name": "장비", "qty": 1},
        {"lcn": "XAA", "name": "조립", "qty": 1, "maint": True},
        {"lcn": "XAA01", "name": "하부 조립", "qty": 1, "maint": False},
        {"lcn": "XAA0101", "name": "부품", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h"},
        {"lcn": "XAB", "name": "RAM 제외", "ref": "Pin", "method": "NPRD", "qty": 1, "lam0": 1, "unit": "h", "ram": False}]}
    t = lcn.build_table(cfg).set_index("lcn")
    assert t.loc["XAA", "maint"] and not t.loc["XAA01", "maint"] and not t.loc["XAA0101", "maint"]   # 물려받음
    assert t.loc["XAA0101", "ram"] and not t.loc["XAB", "ram"]
    assert t.loc["XAA0101", "level"] == 4


def test_nswc_part_has_no_category():
    r = _one(method="NSWC-11", lam0=None, unit="", nswc={"model": "fixed", "value": 2})
    assert r.category == "" and r.lambda_h == pytest.approx(2e-6)
