"""정비 작업 표와 예측 작업 시간 (설계서 4.3절).

표 연결은 GEIA-STD-0007-B 구조를 따른다.
- TASK      (CA): 장비 + LCN + Task Code. 작업 빈도, 예측 평균 경과 시간
- SUBTASK   (CB): TASK 키 + 세부 작업 번호. 세부 작업 시간(분)
- TASK_PART (CI): TASK 키 + 투입 부품 LCN, 수량
- MODE_TASK (BH): 고장 모드 → 작업

계산
- 작업 경과 시간 = 세부 작업 시간 합 ÷ 60 (MIL-STD-1388-2B 표 CA 규칙 k)
- 비계획 작업 빈도(연간) = Σ(α × λ장비) × 연간 운용 시간 (1388-2B DED 430을 단순화)
- 계획 작업 빈도(연간) = 연간 운용 시간 ÷ 작업 주기
- 장비 예측 실수리 시간 = Σ(빈도 × 경과 시간) ÷ Σ 빈도, 비계획 작업만 (MIL-HDBK-470A 4.4.1.6)
"""
from __future__ import annotations

from typing import Mapping

import pandas as pd

from core import maintainability as mnt

FUNCTION = {"H": "교체", "J": "수리", "N": "고장 위치 찾기", "D": "조정", "E": "정렬", "A": "점검", "B": "시험",
            "P": "윤활", "C": "서비스", "Q": "청소", "W": "접근", "R": "떼기", "G": "장착", "S": "분해·조립", "K": "오버홀"}
INTERVAL = {"G": "비계획", "B": "계획", "C": "매일", "L": "매주", "P": "매월", "M": "분기", "N": "반기", "Q": "매년",
            "A": "작업 전", "H": "작업 후", "F": "특별"}
LEVEL = {"C": "운전자", "O": "현장", "F": "정비실", "D": "외주"}
OPERABILITY = {"A": "장비 정지", "B": "가동 중 작업", "G": "떼어 내서 작업"}
SUBTASKS = mnt.ACTIVE_COMPONENTS      # 진단·접근·교체·재조립·조정 시험


def parse_code(code: str) -> dict:
    """Task Code 7자리를 칸별로 나눈다. 허용하지 않는 값이면 ValueError."""
    if len(code) != 7:
        raise ValueError(f"Task Code는 7자리: {code}")
    f, i, lv, sd, op, seq = code[0], code[1], code[2], code[3], code[4], code[5:]
    for val, table, name in ((f, FUNCTION, "작업 기능"), (i, INTERVAL, "주기"), (lv, LEVEL, "정비 수준"), (op, OPERABILITY, "가동 상태")):
        if val not in table:
            raise ValueError(f"{code}: {name} 코드 {val} 없음")
    if sd != "O":
        raise ValueError(f"{code}: 기관 구분은 O로 고정")
    if not (seq.isalnum() and seq.isupper() or seq.isdigit()):
        raise ValueError(f"{code}: 순번 {seq}")
    return {"function": f, "interval": i, "level": lv, "service": sd, "operability": op, "seq": seq,
            "scheduled": i != "G"}


# 공구·시험 장비·정비 물자 대장 (설계서 4.3.1절). 구조는 GEIA-STD-0007-B의 EA(지원 장비, 품번 + 제작사)·
# CG(업무 지원 장비, 작업당 수량)·CI(보급 품목)·HD(단가) 연결을 따른다. 자료 요소 이름과 형식은 따르지 않는다.
SUPPORT_COLUMNS = ["lcn", "part_no", "name", "spec", "kind", "unit", "qty", "maker", "price_krw"]
NO_SIZE_KINDS = ("안전 장비", "정비 물자")   # 이 두 분류 말고는 규격에 숫자(범위·크기·정격)가 있어야 한다


def check_tool(item: Mapping) -> None:
    """측정·체결·인양·시험·가공 장비는 규격(mm, in, N·m, t 등)을 함께 적는다."""
    if item.get("kind") not in NO_SIZE_KINDS and not any(ch.isdigit() for ch in str(item.get("spec", ""))):
        raise ValueError(f"공구 규격이 없다(범위·크기·정격을 적는다): {item.get('part_no')} {item.get('name')}")


def support_table(cfg: Mapping) -> pd.DataFrame:
    """공구 대장(config/press_line_support.yaml)을 표로 펼치고 검사한다."""
    from core import lcn as lc
    df = pd.DataFrame(cfg["items"], columns=SUPPORT_COLUMNS)
    for r in cfg["items"]:
        lc.check_lcn(r["lcn"])
        check_tool(r)
    for col in ("lcn", "part_no"):
        if not df[col].is_unique:
            raise ValueError(f"공구 {col} 중복: {df[col][df[col].duplicated()].tolist()}")
    return df


def build_tables(cfg: Mapping, lcn_table: pd.DataFrame, modes: pd.DataFrame, codes: Mapping[str, str],
                 items: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """설정을 TASK·SUBTASK·TASK_PART·MODE_TASK 표로 펼치고 검사한다.

    lcn_table: core.lcn.rollup 결과, modes: FMECA 고장 모드(mode_id, equipment_id, alpha, lambda_p)
    codes: {장비 ID: LCN 1글자}
    """
    eq_of = {v: k for k, v in codes.items()}
    known_lcn = set(lcn_table.lcn)
    mode_ids = set(modes.mode_id)
    tasks, subs, parts, links, tools = [], [], [], [], []
    maint = dict(zip(lcn_table.lcn, lcn_table["maint"])) if "maint" in lcn_table else {}
    item_of = {} if items is None else dict(zip(items.part_no, items.itertuples()))
    for t in cfg["tasks"]:
        p = parse_code(t["code"])
        lcn = t["lcn"]
        if lcn not in known_lcn:
            raise ValueError(f"{lcn} {t['code']}: LCN 구성표에 없음")
        eq = eq_of[lcn[0]]
        key = {"equipment_id": eq, "lcn": lcn, "task_code": t["code"]}
        mins = list(t["min"])
        if len(mins) != len(SUBTASKS):
            raise ValueError(f"{lcn} {t['code']}: 세부 작업 시간은 {len(SUBTASKS)}개")
        tparts = t.get("parts", [])
        if p["function"] == "H" and lcn not in {x[0] for x in tparts}:
            raise ValueError(f"{lcn} {t['code']}: 교체 작업은 자기 LCN 부품을 넣어야 한다")
        tmodes = t.get("modes", [])
        support = bool(t.get("support", False))
        if support and tmodes:
            raise ValueError(f"{lcn} {t['code']}: 준비 작업에는 고장 모드를 연결하지 않는다")
        if p["scheduled"] and tmodes:
            raise ValueError(f"{lcn} {t['code']}: 계획 작업에는 고장 모드를 연결하지 않는다")
        if not p["scheduled"] and not support and not tmodes:
            raise ValueError(f"{lcn} {t['code']}: 비계획 작업은 고장 모드가 필요하다")
        if p["scheduled"] and not t.get("interval_h"):
            raise ValueError(f"{lcn} {t['code']}: 계획 작업은 주기(interval_h)가 필요하다")
        if not maint.get(lcn, True):
            raise ValueError(f"{lcn} {t['code']}: 정비 분석 대상(maint)이 아닌 품목에는 작업을 만들지 않는다")
        for pn, q in t.get("tools", []):
            if items is not None and pn not in item_of:
                raise ValueError(f"{lcn} {t['code']}: 공구 대장에 없는 품번 {pn}")
            tools.append({**key, "tool_part_no": pn, "qty": q})
        tasks.append({**key, "name": t["name"], **p, "support": support, "interval_h": t.get("interval_h"),
                      "met_h": sum(mins) / 60, "tools": ";".join(f"{pn}×{q:g}" for pn, q in t.get("tools", [])), "caution": t.get("caution", ""),
                      "pre_proc": ";".join(t.get("pre", [])), "post_proc": ";".join(t.get("post", []))})
        n = 0
        for comp, m in zip(SUBTASKS, mins):
            if m > 0:
                n += 1
                subs.append({**key, "subtask_no": f"{n:03d}", "component": comp, "minutes": float(m)})
        for plcn, q in tparts:
            if plcn not in known_lcn:
                raise ValueError(f"{lcn} {t['code']}: 투입 부품 {plcn}이 구성표에 없음")
            parts.append({**key, "part_lcn": plcn, "qty": int(q)})
        for mid in tmodes:
            if mid not in mode_ids:
                raise ValueError(f"{lcn} {t['code']}: 고장 모드 {mid} 없음")
            links.append({"mode_id": mid, **key})
    task = pd.DataFrame(tasks)
    if task.duplicated(["equipment_id", "lcn", "task_code"]).any():
        raise ValueError("작업 키(LCN + Task Code) 중복")
    keys = set(task.lcn + " " + task.task_code)
    for r in task.itertuples():          # 예비·차후 절차는 다른 작업을 참조만 한다(시간을 더하지 않음)
        for q in filter(None, (r.pre_proc + ";" + r.post_proc).split(";")):
            if q not in keys:
                raise ValueError(f"{r.lcn} {r.task_code}: 예비·차후 절차 {q}이 작업 표에 없음")
            if q == f"{r.lcn} {r.task_code}":
                raise ValueError(f"{r.lcn} {r.task_code}: 자기 자신을 예비·차후 절차로 둘 수 없다")
    link = pd.DataFrame(links)
    missing = mode_ids - set(link.mode_id)
    if missing:
        raise ValueError(f"작업이 없는 고장 모드: {sorted(missing)}")
    link["share"] = 1 / link.groupby("mode_id").mode_id.transform("size")    # 한 모드를 여러 작업이 나눠 맡으면 균등 배분
    tt = pd.DataFrame(tools, columns=["equipment_id", "lcn", "task_code", "tool_part_no", "qty"])
    return {"task": task, "subtask": pd.DataFrame(subs), "task_part": pd.DataFrame(parts), "mode_task": link, "task_tool": tt}


def task_frequency(tables: Mapping[str, pd.DataFrame], modes: pd.DataFrame, aor_h: float) -> pd.DataFrame:
    """작업별 연간 빈도와 예측 경과 시간."""
    task = tables["task"].copy()
    m = tables["mode_task"].merge(modes[["mode_id", "alpha", "lambda_p"]], on="mode_id")
    m["rate"] = m.share * m.alpha * m.lambda_p
    rate = m.groupby(["equipment_id", "lcn", "task_code"]).rate.sum()
    idx = list(zip(task.equipment_id, task.lcn, task.task_code))
    corrective = [rate.get(k, 0.0) * aor_h for k in idx]
    task["annual_freq"] = [0.0 if sp else aor_h / iv if s else c
                           for sp, s, iv, c in zip(task.support, task.scheduled, task.interval_h, corrective)]
    return task


def predicted_mct(task: pd.DataFrame) -> pd.Series:
    """장비별 예측 실수리 시간(시간). 비계획 작업만, 빈도 가중 평균."""
    c = task[~task.scheduled & ~task.support]
    return c.groupby("equipment_id").apply(lambda g: mnt.predicted_mttr(g.annual_freq, g.met_h), include_groups=False)


def assembly_mct(task: pd.DataFrame, assy_len: int = 3) -> pd.Series:
    """조립체(LCN 앞 assy_len자리, 기본 레벨 2)별 예측 실수리 시간(시간). 비계획 작업만, 빈도 가중 평균.

    비계획 작업이 없는 조립체는 결과에 나오지 않는다(값 없음).
    """
    c = task[~task.scheduled & ~task.support & (task.lcn.str.len() >= assy_len)].copy()
    c["assy"] = c.lcn.str[:assy_len]
    return c.groupby("assy").apply(lambda g: mnt.predicted_mttr(g.annual_freq, g.met_h), include_groups=False)
