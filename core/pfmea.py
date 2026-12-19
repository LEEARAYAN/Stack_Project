"""P-FMEA 위험 분석 (AIAG-VDA FMEA 핸드북, docs/references/fmea-criteria.md).

AP 조회표는 핸드북 부록 C2.5를 따른다(fmea-criteria.md 3장). RPN은 참고값으로만 쓴다.
"""
from __future__ import annotations

from enum import Enum


class ActionStatus(str, Enum):
    OPEN = "미착수"
    DECISION_PENDING = "결정 대기"
    IMPLEMENTATION_PENDING = "실행 대기"
    COMPLETED = "완료"
    NOT_IMPLEMENTED = "미실행"


def _s_band(s: int) -> str:
    return "9-10" if s >= 9 else "7-8" if s >= 7 else "4-6" if s >= 4 else "2-3" if s >= 2 else "1"


def _o_band(o: int) -> str:
    return "8-10" if o >= 8 else "6-7" if o >= 6 else "4-5" if o >= 4 else "2-3" if o >= 2 else "1"


def _d_index(d: int) -> int:
    return 0 if d >= 7 else 1 if d >= 5 else 2 if d >= 2 else 3


# (S 구간, O 구간) → [D 7~10, D 5~6, D 2~4, D 1]
_AP = {
    ("9-10", "8-10"): "HHHH", ("9-10", "6-7"): "HHHH", ("9-10", "4-5"): "HHHM",
    ("9-10", "2-3"): "HMLL", ("9-10", "1"): "LLLL",
    ("7-8", "8-10"): "HHHH", ("7-8", "6-7"): "HHHM", ("7-8", "4-5"): "HMMM",
    ("7-8", "2-3"): "MMLL", ("7-8", "1"): "LLLL",
    ("4-6", "8-10"): "HHMM", ("4-6", "6-7"): "MMML", ("4-6", "4-5"): "MLLL",
    ("4-6", "2-3"): "LLLL", ("4-6", "1"): "LLLL",
    ("2-3", "8-10"): "MMLL", ("2-3", "6-7"): "LLLL", ("2-3", "4-5"): "LLLL",
    ("2-3", "2-3"): "LLLL", ("2-3", "1"): "LLLL",
}


def _check(v: int, name: str) -> None:
    if not (isinstance(v, int) and 1 <= v <= 10):
        raise ValueError(f"{name}는 1~10 정수여야 한다: {v}")


def action_priority(s: int, o: int, d: int) -> str:
    for v, n in ((s, "S"), (o, "O"), (d, "D")):
        _check(v, n)
    if s == 1:
        return "L"
    return _AP[(_s_band(s), _o_band(o))][_d_index(d)]


def rpn(s: int, o: int, d: int) -> int:
    return s * o * d


def characteristic_class(ap: str, s: int, critical_min_severity: int = 9) -> str:
    """최초 AP → SPC 특성 등급 (fmea-criteria.md 6.1)."""
    if ap == "H":
        return "Critical" if s >= critical_min_severity else "Major"
    return {"M": "Minor", "L": "Others"}[ap]


PREVENTION_O_RANGE = {"none": (10, 10), "behavioral": (4, 9), "best_practice": (2, 3), "technical": (1, 1)}


def occurrence_allowed(prevention_type: str, o: int) -> bool:
    """예방 관리 유형으로 허용되는 O 범위인지 확인한다 (system-design.md 3.3)."""
    lo, hi = PREVENTION_O_RANGE[prevention_type]
    return lo <= o <= hi

# ------------------------------------------------------------------ 양식 34열 표 (docs/references/pfmea-template-review.md)
WORK_ELEMENT_4M = ("Machine", "Man", "Material", "EnvironMent", "Method", "Measurement")   # 핸드북 3.2.3
DATA_AVAILABILITY = ("착수 가능", "부분 가능", "현 데이터로 불가")

# 양식 A~AH 열 순서. 뒤의 열은 이 프로젝트에만 있는 연결 열이다.
FORM_COLUMNS = [
    "issue_no", "history", "process_item", "step_id", "work_element_4m",                        # A~E (D는 공정 단계 ID)
    "func_item", "func_step", "func_element",                                                   # F~H
    "effect_plant", "effect_ship_to", "effect_end_user", "s", "mode", "cause",                  # I~N
    "prevention", "o", "detection", "d", "ap", "special_char",                                  # O~T
    "prev_action", "det_action", "owner", "target_date", "action_status", "action_evidence",    # U~Z
    "s_new", "o_new", "d_new", "ap_new", "remark",                                              # AA~AE
    "data_availability", "data_columns", "standard_memo",                                       # AF~AH
]
EXTRA_COLUMNS = ["pfmea_id", "element", "trigger_type", "trigger_ref", "first_occurred", "last_occurred", "occurrence_days",
                 "defect_type", "characteristic", "prevention_type", "linked_fmeca", "rpn_ref"]


def build_table(item: dict, rows: list[dict], defects, crit_min_s: int = 9):
    """설정을 양식 34열 P-FMEA 표로 펼친다.

    defects: 일별 불량 기록(production_date, defect_type, defect_name, defect_count).
    발생 기록이 없는 불량 유형으로 행을 만들면 오류다(P-FMEA는 발생했을 때만 만든다).
    """
    import pandas as pd

    occ = defects[defects.defect_count > 0].groupby("defect_type").production_date.agg(["min", "max", "count"])
    names = defects.drop_duplicates("defect_type").set_index("defect_type").defect_name
    out = []
    for n, r in enumerate(rows, 1):
        pid = r["id"]
        if r["work_element_4m"] not in WORK_ELEMENT_4M:
            raise ValueError(f"{pid}: 4M 범주가 아님 ({r['work_element_4m']})")
        if r["data_availability"] not in DATA_AVAILABILITY:
            raise ValueError(f"{pid}: 데이터 가용성 값 ({r['data_availability']})")
        if r["defect_type"] not in occ.index:
            raise ValueError(f"{pid}: 불량 유형 {r['defect_type']}의 발생 기록이 없다. P-FMEA는 발생했을 때만 만든다")
        if not occurrence_allowed(r["prevention_type"], r["O"]):
            raise ValueError(f"{pid}: 예방 관리 유형과 O가 맞지 않음")
        if r["s_new"] > r["S"]:
            raise ValueError(f"{pid}: 예측 S가 현재 S보다 클 수 없다")
        status = r.get("action_status", ActionStatus.OPEN.value)
        if status not in {s.value for s in ActionStatus}:
            raise ValueError(f"{pid}: 조치 상태 값 ({status})")
        o = occ.loc[r["defect_type"]]
        ap = action_priority(r["S"], r["O"], r["D"])
        out.append({
            "issue_no": n, "history": r.get("history", "신규작성"),
            "process_item": f"{item['process_item']} / {r['element']}", "step_id": r["step"], "work_element_4m": r["work_element_4m"],
            "func_item": item["function"], "func_step": r["func_step"], "func_element": r["func_element"],
            "effect_plant": r["effect_plant"], "effect_ship_to": r["effect_ship_to"], "effect_end_user": r["effect_end_user"],
            "s": r["S"], "mode": r["mode"], "cause": r["cause"],
            "prevention": r["prevention"], "o": r["O"], "detection": r["detection"], "d": r["D"], "ap": ap,
            "special_char": "안전(S)" if r["S"] >= crit_min_s else "-",
            "prev_action": r["prev_action"], "det_action": r["det_action"], "owner": r["owner"], "target_date": r["target_date"],
            "action_status": status, "action_evidence": r.get("action_evidence", ""),
            "s_new": r["s_new"], "o_new": r["o_new"], "d_new": r["d_new"], "ap_new": action_priority(r["s_new"], r["o_new"], r["d_new"]),
            "remark": r.get("remark", ""),
            "data_availability": r["data_availability"], "data_columns": r["data_columns"], "standard_memo": r["standard_memo"],
            "pfmea_id": pid, "element": r["element"], "trigger_type": "불량",
            "trigger_ref": f"press_daily_quality 불량 유형 {r['defect_type']} ({names[r['defect_type']]})",
            "first_occurred": o["min"], "last_occurred": o["max"], "occurrence_days": int(o["count"]),
            "defect_type": r["defect_type"], "characteristic": r["characteristic"], "prevention_type": r["prevention_type"],
            "linked_fmeca": ";".join(r["linked_fmeca"]), "rpn_ref": r["S"] * r["O"] * r["D"],
        })
    return pd.DataFrame(out)[FORM_COLUMNS + EXTRA_COLUMNS]
