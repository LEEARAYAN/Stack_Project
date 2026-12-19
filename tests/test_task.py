"""정비 작업 표 시험 (설계서 4.3절)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import data, lcn, task as tk  # noqa: E402

LCN_CFG = {"spm": 30, "env": "GF", "quality": "Commercial", "parts": [
    {"lcn": "X", "name": "장비", "qty": 1},
    {"lcn": "XAA", "name": "밸브", "ref": "Valve,Solenoid", "method": "NPRD", "qty": 1, "lam0": 100, "unit": "h"},
    {"lcn": "XAB", "name": "베어링", "ref": "Bearing,Roller", "method": "NPRD", "qty": 1, "lam0": 300, "unit": "h"},
]}
MODES = pd.DataFrame([
    {"mode_id": "M1", "equipment_id": "EQ-X", "alpha": 0.25, "lambda_p": 400e-6},
    {"mode_id": "M2", "equipment_id": "EQ-X", "alpha": 0.75, "lambda_p": 400e-6},
])
CODES = {"EQ-X": "X"}


def table():
    return lcn.rollup(lcn.build_table(LCN_CFG), 30)


def cfg(*extra):
    return {"annual_operating_hours": 1000, "tasks": [
        {"lcn": "XAA", "code": "HGOOAAA", "name": "밸브 교체", "min": [30, 0, 30, 0, 60], "parts": [["XAA", 1]], "modes": ["M1"]},
        {"lcn": "XAB", "code": "HGOOAAA", "name": "베어링 교체", "min": [60, 60, 60, 60, 60], "parts": [["XAB", 2]], "modes": ["M2"]},
        {"lcn": "XAB", "code": "ALOOAAA", "name": "베어링 점검", "min": [0, 0, 0, 0, 30], "interval_h": 100},
        *extra]}


def test_parse_code():
    p = tk.parse_code("HGOOAAA")
    assert (p["function"], p["interval"], p["level"], p["operability"], p["seq"], p["scheduled"]) == ("H", "G", "O", "A", "AA", False)
    assert tk.parse_code("PCOOBAA")["scheduled"]
    for bad in ("HGOOAA", "ZGOOAAA", "HZOOAAA", "HGOXAAA"):
        with pytest.raises(ValueError):
            tk.parse_code(bad)


def test_frequency_and_mct_hand_calc():
    t = tk.build_tables(cfg(), table(), MODES, CODES)
    assert len(t["subtask"]) == 3 + 5 + 1          # 시간이 0인 세부 작업은 만들지 않는다
    f = tk.task_frequency(t, MODES, 1000).set_index(["lcn", "task_code"])
    # 밸브: 0.25 × 400e-6 × 1000 = 0.1회, 베어링: 0.75 × 400e-6 × 1000 = 0.3회, 점검: 1000 / 100 = 10회
    assert f.loc[("XAA", "HGOOAAA"), "annual_freq"] == pytest.approx(0.1)
    assert f.loc[("XAB", "HGOOAAA"), "annual_freq"] == pytest.approx(0.3)
    assert f.loc[("XAB", "ALOOAAA"), "annual_freq"] == pytest.approx(10)
    assert f.loc[("XAA", "HGOOAAA"), "met_h"] == pytest.approx(2.0)
    # 예측 실수리 시간 = (0.1 × 2 + 0.3 × 5) / 0.4 = 4.25 h, 계획 작업은 빼고
    assert tk.predicted_mct(f.reset_index())["EQ-X"] == pytest.approx(4.25)


@pytest.mark.parametrize("bad", [
    {"lcn": "XAA", "code": "HGOOAAB", "name": "자기 부품 없는 교체", "min": [1, 1, 1, 1, 1], "modes": ["M1"]},
    {"lcn": "XAZ", "code": "DGOOAAA", "name": "없는 LCN", "min": [1, 1, 1, 1, 1], "modes": ["M1"]},
    {"lcn": "XAA", "code": "DGOOAAA", "name": "고장 모드 없음", "min": [1, 1, 1, 1, 1]},
    {"lcn": "XAA", "code": "ALOOAAB", "name": "주기 없음", "min": [1, 1, 1, 1, 1]},
    {"lcn": "XAA", "code": "DGOOAAA", "name": "없는 모드", "min": [1, 1, 1, 1, 1], "modes": ["M9"]},
    {"lcn": "XAA", "code": "HGOOAAA", "name": "키 중복", "min": [1, 1, 1, 1, 1], "parts": [["XAA", 1]], "modes": ["M1"]},
])
def test_validate_rejects(bad):
    with pytest.raises(ValueError):
        tk.build_tables(cfg(bad), table(), MODES, CODES)


def test_every_mode_needs_task():
    c = cfg()
    c["tasks"] = [x for x in c["tasks"] if x.get("modes") != ["M2"]]
    with pytest.raises(ValueError):
        tk.build_tables(c, table(), MODES, CODES)


def test_press_line_tasks():
    lc = data.config("press_line_lcn")
    lt = lcn.rollup(lcn.build_table(lc), lc["spm"])
    fm = pd.DataFrame(data.config("press_line_fmea")["fmeca_modes"]).rename(columns={"id": "mode_id", "equipment": "equipment_id"})
    pr = lcn.equipment_prior(lt, lc["equipment"]).set_index("equipment_id").prior_lambda_per_h
    fm["lambda_p"] = fm.equipment_id.map(pr)
    tc = data.config("press_line_tasks")
    t = tk.build_tables(tc, lt, fm, lc["equipment"])
    f = tk.task_frequency(t, fm, tc["annual_operating_hours"])
    # 고장 모드 17개 모두 작업이 있고, 비계획 작업 빈도 합 = 장비 고장률 × 연간 운용 시간 (α 합 = 1)
    assert set(t["mode_task"].mode_id) == set(fm.mode_id)
    tot = f[~f.scheduled].groupby("equipment_id").annual_freq.sum()
    assert (tot - pr[tot.index] * tc["annual_operating_hours"]).abs().max() < 1e-9
    mct = tk.predicted_mct(f)
    assert set(mct.index) == set(lc["equipment"]) and mct.between(0.5, 12).all()

def test_pre_post_and_support():
    c = cfg({"lcn": "X", "code": "WGOOAAA", "name": "전원 차단", "min": [0, 10, 0, 0, 0], "support": True})
    c["tasks"][0]["pre"] = ["X WGOOAAA"]
    c["tasks"][0]["post"] = ["XAB ALOOAAA"]
    t = tk.build_tables(c, table(), MODES, CODES)
    f = tk.task_frequency(t, MODES, 1000).set_index(["lcn", "task_code"])
    assert f.loc[("XAA", "HGOOAAA"), "pre_proc"] == "X WGOOAAA"
    assert f.loc[("XAA", "HGOOAAA"), "post_proc"] == "XAB ALOOAAA"
    # 준비 작업은 빈도 0, MTTR 계산에서 빠진다. 예비 절차 시간은 본 작업 시간에 더하지 않는다
    assert f.loc[("X", "WGOOAAA"), "annual_freq"] == 0
    assert f.loc[("XAA", "HGOOAAA"), "met_h"] == pytest.approx(2.0)
    assert tk.predicted_mct(f.reset_index())["EQ-X"] == pytest.approx(4.25)
    # 조립체별: XAA = 2 h, XAB = 5 h
    a = tk.assembly_mct(f.reset_index())
    assert a["XAA"] == pytest.approx(2.0) and a["XAB"] == pytest.approx(5.0)


@pytest.mark.parametrize("ref", ["XAZ DGOOAAA", "XAA HGOOAAA"])   # 없는 작업, 자기 자신
def test_pre_post_rejects(ref):
    c = cfg()
    c["tasks"][0]["post"] = [ref]
    with pytest.raises(ValueError):
        tk.build_tables(c, table(), MODES, CODES)


def test_lcn_basis_and_mtbf():
    t = table().set_index("lcn")
    assert t.loc["XAA", "part_mtbf_h"] == pytest.approx(1e6 / 100)
    assert t.loc["X", "assy_mtbf_h"] == pytest.approx(1e6 / 400)
    assert "100 /10⁶ h" in t.loc["XAA", "basis"] and t.loc["X", "basis"] == ""


ITEMS = {"items": [
    {"lcn": "TAA01", "part_no": "TL-1101", "name": "토크 렌치", "spec": "20~100 N·m, 3/8 in 각 드라이브", "kind": "체결 공구", "unit": "EA", "qty": 1, "maker": "MK-A", "price_krw": 1},
    {"lcn": "TAG01", "part_no": "MT-1701", "name": "탈지 세척제", "spec": "1 L 캔", "kind": "정비 물자", "unit": "L", "qty": 5, "maker": "MK-B", "price_krw": 1},
]}


@pytest.mark.parametrize("item", [
    {"lcn": "TAA02", "part_no": "TL-1102", "name": "토크 렌치", "spec": "", "kind": "체결 공구"},
    {"lcn": "TAB01", "part_no": "TL-1201", "name": "하이트 게이지", "spec": "정밀", "kind": "측정 공구"},
    {"lcn": "TAD01", "part_no": "TL-1401", "name": "천장 크레인", "spec": "공장 설비", "kind": "인양·운반 장비"},
])
def test_tool_without_size_rejected(item):
    with pytest.raises(ValueError, match="공구 규격"):
        tk.support_table({"items": ITEMS["items"] + [item]})


def test_tool_ledger_and_task_link():
    items = tk.support_table(ITEMS)
    assert len(items) == 2
    c = cfg()
    c["tasks"][0]["tools"] = [["TL-1101", 1], ["MT-1701", 0.5]]
    tt = tk.build_tables(c, table(), MODES, CODES, items)["task_tool"]
    assert tt.tool_part_no.tolist() == ["TL-1101", "MT-1701"] and tt.qty.tolist() == [1, 0.5]
    c["tasks"][0]["tools"] = [["TL-9999", 1]]
    with pytest.raises(ValueError, match="공구 대장에 없는 품번"):
        tk.build_tables(c, table(), MODES, CODES, items)
    with pytest.raises(ValueError):   # 공구 LCN도 번호 규칙(I·O 제외)을 따른다
        tk.support_table({"items": [{**ITEMS["items"][0], "lcn": "TAI01"}]})


def test_task_on_non_maint_item_rejected():
    lc_cfg = {**LCN_CFG, "parts": [*LCN_CFG["parts"][:2], {**LCN_CFG["parts"][2], "maint": False}]}
    with pytest.raises(ValueError, match="정비 분석 대상"):
        tk.build_tables(cfg(), lcn.rollup(lcn.build_table(lc_cfg), 30), MODES, CODES)
