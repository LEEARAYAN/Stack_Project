"""P-FMEA 양식 34열 표와 고장 기록–작업 연결 시험."""
import copy
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import data, pfmea  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
DEFECTS = pd.DataFrame([
    {"production_date": "2020-05-04", "defect_type": 1, "defect_name": "주름 발생", "defect_count": 0},
    {"production_date": "2020-05-05", "defect_type": 1, "defect_name": "주름 발생", "defect_count": 2},
    {"production_date": "2020-05-06", "defect_type": 1, "defect_name": "주름 발생", "defect_count": 1},
    {"production_date": "2020-05-04", "defect_type": 2, "defect_name": "터짐 발생", "defect_count": 0},
])


def cfg():
    fm = data.config("press_line_fmea")
    return fm["pfmea_item"], copy.deepcopy(fm["pfmea"][:2])     # 주름(불량 유형 1) 두 행


def test_form_columns_and_trigger():
    item, rows = cfg()
    t = pfmea.build_table(item, rows, DEFECTS)
    assert list(t.columns[:34]) == pfmea.FORM_COLUMNS and len(pfmea.FORM_COLUMNS) == 34
    r = t.iloc[0]
    assert r.issue_no == 1 and r.process_item == "프레스 라인 / 블랭크 홀더 압력"
    # 발생 근거: 불량 수가 0인 날은 세지 않는다
    assert (r.first_occurred, r.last_occurred, r.occurrence_days) == ("2020-05-05", "2020-05-06", 2)
    assert r.ap == pfmea.action_priority(int(r.s), int(r.o), int(r.d))
    assert r.ap_new == pfmea.action_priority(int(r.s_new), int(r.o_new), int(r.d_new))
    assert r.special_char == "-"                     # S 7 < 9


def test_no_occurrence_no_row():
    item, rows = cfg()
    rows[0]["defect_type"] = 2                       # 터짐은 이 기록에서 한 번도 발생하지 않았다
    with pytest.raises(ValueError, match="발생"):
        pfmea.build_table(item, rows, DEFECTS)


@pytest.mark.parametrize("key,val", [("work_element_4m", "Tool"), ("data_availability", "가능"), ("s_new", 9), ("action_status", "진행")])
def test_rejects(key, val):
    item, rows = cfg()
    rows[0][key] = val
    with pytest.raises(ValueError):
        pfmea.build_table(item, rows, DEFECTS)


def test_dataset_pfmea_and_repair_task():
    pf = pd.read_csv(PROCESSED / "pfmea.csv")
    q = pd.read_csv(PROCESSED / "press_daily_quality.csv")
    assert set(pfmea.FORM_COLUMNS) <= set(pf.columns)
    assert pf.occurrence_days.min() >= 1 and set(pf.defect_type) <= set(q[q.defect_count > 0].defect_type)
    rep = pd.read_csv(PROCESSED / "repair_event.csv").merge(pd.read_csv(PROCESSED / "failure_event.csv"), on="failure_id")
    mt = pd.read_csv(PROCESSED / "mode_task.csv")
    # 모든 고장 기록에 수행 작업이 있고, 그 작업은 고장 모드에 연결된 작업이다
    assert rep.task_code.notna().all()
    pairs = set(zip(mt.mode_id, mt.lcn, mt.task_code))
    assert all((m, l, c) in pairs for m, l, c in zip(rep.mode_id, rep.task_lcn, rep.task_code))
