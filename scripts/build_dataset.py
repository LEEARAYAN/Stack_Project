"""통합 데이터셋 구축: data/ 원천 데이터 + 가상 데이터 → data/processed/*.csv

실행: python scripts/build_dataset.py
- 실데이터(source = kamp)는 원천 파일에서 읽어 정리만 한다.
- 가상 데이터(source = synthetic)는 config/synthetic.yaml의 시드·분포로 만든다. 다시 실행해도 같은 결과가 나온다.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import fmeca, lcn, maintainability as mnt, pfmea, ram, task as tk  # noqa: E402

RAW = ROOT / "data"
OUT = ROOT / "data" / "processed"
PRESS_XLSX = RAW / "03. Press Machine" / "dataset" / "Press_RawDataSet.xlsx"
CNC_DIR = RAW / "02. CNC Machine" / "dataset" / "CNC 비식별화 원본데이터_1209"
FORD_DIR = RAW / "01. Ford Engine" / "dataset"

DEFECT_NAMES = {1: "주름 발생", 2: "터짐 발생", 3: "버 발생"}
CITE = {
    "kamp_press": "중소벤처기업부, KAMP, 프레스기 AI 데이터셋, KAIST(울산과학기술원, ㈜이피엠솔루션즈), 2020.12.14.",
    "kamp_cnc": "중소벤처기업부, KAMP, CNC 머신 AI 데이터셋, KAIST(울산과학기술원, ㈜이피엠솔루션즈), 2020.12.14.",
    "kamp_ford": "중소벤처기업부, KAMP, Ford 엔진 진동 AI 데이터셋, KAIST(AI 대학원 최재식교수), 2020.12.14.",
}

manifest: list[dict] = []


def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "config" / name).read_text(encoding="utf-8"))


def save(df: pd.DataFrame, name: str, source: str, desc: str) -> None:
    path = OUT / name
    df.to_csv(path, index=False, encoding="utf-8-sig")
    manifest.append({"file": name, "rows": len(df), "columns": df.shape[1], "source": source, "description": desc})
    print(f"  {name:28} {len(df):>8,} rows  [{source}]")


# ------------------------------------------------------------------ 실데이터: 프레스
def build_press():
    wb = load_workbook(PRESS_XLSX, read_only=True, data_only=True)
    rows = list(wb["Press_RawDataSet"].iter_rows(min_row=2, values_only=True))

    # idx가 1로 돌아가는 지점이 하루의 시작이다. 날짜가 깨진 행(시각만 있거나 2138년 같은 값)은 블록의 정상 날짜로 복원한다.
    blocks, cur = [], []
    for r in rows:
        if r[0] == 1 and cur:
            blocks.append(cur)
            cur = []
        cur.append(r)
    blocks.append(cur)

    recs, stroke = [], 0
    for b in blocks:
        valid = Counter(v.date() for v in (r[3] for r in b) if isinstance(v, dt.datetime) and v.year == 2020)
        day = valid.most_common(1)[0][0]
        for r in b:
            stroke += 1
            ok = isinstance(r[3], dt.datetime) and r[3].date() == day
            recs.append({
                "measurement_id": f"PM-{stroke:06d}", "equipment_id": "EQ-PRS", "kamp_machine": r[1], "item_no": r[2],
                "production_date": day.isoformat(), "day_seq": r[0], "stroke_no": stroke,
                "press_time_ms": r[4], "pressure_1": r[5], "pressure_2": r[6], "pressure_5": r[7],
                "date_repaired": int(not ok), "source": "kamp",
            })
    meas = pd.DataFrame(recs)

    q = list(wb["Quality result"].iter_rows(min_row=2, values_only=True))
    produced = meas.groupby("production_date").size()
    qrecs = []
    for r in q:
        if r[0] is None:
            continue
        d = r[3].date().isoformat()
        qrecs.append({
            "production_date": d, "defect_type": r[5], "defect_name": DEFECT_NAMES[r[5]], "defect_count": r[4],
            # 측정 데이터가 없는 날(2020.05.19.)은 생산 수를 비워 불량률 계산에서 뺀다
            "produced_qty": int(produced[d]) if d in produced else None,
            "kamp_row_label": r[1], "source": "kamp",
        })
    qual = pd.DataFrame(qrecs).astype({"produced_qty": "Int64"})
    return meas, qual


# ------------------------------------------------------------------ 실데이터: CNC
def build_cnc():
    exp = pd.read_csv(CNC_DIR / "train.csv").rename(columns={"No": "experiment_no"})
    parts = []
    for f in sorted((CNC_DIR / "CNC Virtual Data set _v2").glob("experiment_*.csv")):
        no = int(f.stem.split("_")[1])
        d = pd.read_csv(f)
        d.insert(0, "sample_no", range(1, len(d) + 1))
        d.insert(0, "experiment_no", no)
        parts.append(d)
    ts = pd.concat(parts, ignore_index=True)
    exp["n_samples"] = exp["experiment_no"].map(ts.groupby("experiment_no").size())
    exp["source"] = "kamp"
    ts["source"] = "kamp"
    return exp, ts


# ------------------------------------------------------------------ 실데이터: Ford
def read_arff(path: Path) -> list[list[str]]:
    out, data = [], False
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("%"):
                continue
            if data:
                out.append(s.split(","))
            elif s.lower().startswith("@data"):
                data = True
    return out


def build_ford():
    frames = []
    for split in ("TRAIN", "TEST"):
        rows = read_arff(FORD_DIR / f"FordA_{split}.arff")
        arr = np.array([[float(v) for v in r[:-1]] for r in rows])
        df = pd.DataFrame(arr, columns=[f"t{i:03d}" for i in range(arr.shape[1])])
        df.insert(0, "label", [int(float(r[-1])) for r in rows])
        df.insert(0, "split", split.lower())
        frames.append(df)
    ford = pd.concat(frames, ignore_index=True)
    ford.insert(0, "signal_id", [f"FD-{i:05d}" for i in range(1, len(ford) + 1)])
    ford["source"] = "kamp"
    return ford


# ------------------------------------------------------------------ 분석 기준 (가정)
def build_lcn(cfg):
    t = lcn.rollup(lcn.build_table(cfg), cfg["spm"])
    t["source"] = "synthetic"
    return t, lcn.equipment_prior(t, cfg["equipment"])


def build_tasks(cfg, lcn_t, modes, codes, items):
    tables = tk.build_tables(cfg, lcn_t, modes, codes, items)
    tables["task"] = tk.task_frequency(tables, modes, cfg["annual_operating_hours"])
    for df in tables.values():
        df["source"] = "synthetic"
    return tables


def build_master(syn, pl, fm, profile, prior, qual):
    proc = pd.DataFrame([{**{k: pl["process"][k] for k in ("id", "name", "product")}, "source": "synthetic"}]) \
        .rename(columns={"id": "process_id"})
    steps = pd.DataFrame(fm["process_steps"]).rename(columns={"id": "step_id"})
    steps.insert(0, "process_id", pl["process"]["id"])
    steps["source"] = "synthetic"

    eq = pd.DataFrame(syn["equipment"]).rename(columns={"id": "equipment_id", "step": "step_id", "aas": "aas_file"})
    eq["rbd"] = "series"
    eq = eq.merge(prior[["equipment_id", "lcn", "prior_mtbf", "prior_lambda_per_h"]], on="equipment_id", how="left")
    if eq.prior_mtbf.isna().any():
        raise ValueError(f"LCN 구성표가 없는 장비: {eq.equipment_id[eq.prior_mtbf.isna()].tolist()}")
    eq["source"] = "synthetic"

    t = profile["period_hours"]
    modes = pd.DataFrame(fm["fmeca_modes"]).rename(columns={"id": "mode_id", "equipment": "equipment_id"})
    lam = dict(zip(eq["equipment_id"], eq["prior_lambda_per_h"]))
    modes["beta"] = modes["beta_class"].map(profile["fmeca_beta"])
    modes["lambda_p"] = modes["equipment_id"].map(lam)
    modes["cm_8760h"] = [fmeca.mode_criticality(b, a, l, t) for b, a, l in zip(modes["beta"], modes["alpha"], modes["lambda_p"])]
    bad = [k for k, ok in fmeca.check_alpha(modes.to_dict("records")).items() if not ok]
    if bad:
        raise ValueError(f"α 합이 1이 아닌 장비: {bad}")
    modes["source"] = "synthetic"

    pf = pfmea.build_table(fm["pfmea_item"], fm["pfmea"], qual, profile["characteristic_class"]["critical_min_severity"])
    pf["source"] = "synthetic"

    order = {"Critical": 0, "Major": 1, "Minor": 2, "Others": 3}
    crit = profile["characteristic_class"]["critical_min_severity"]
    chars = []
    for c in pl["characteristics"]:
        linked = pf[pf.characteristic == c["id"]]
        classes = [pfmea.characteristic_class(a, s, crit) for a, s in zip(linked.ap, linked.s)] or ["Others"]
        chars.append({
            "characteristic_id": c["id"], "process_id": pl["process"]["id"], "step_id": "ST-40", "equipment_id": "EQ-PRS",
            "column": c["column"], "name": c["name"], "unit": c["unit"], "kind": c["kind"],
            "class": min(classes, key=order.get), "class_basis": ";".join(linked.pfmea_id) or "연결 없음",
            "lsl_A": c["spec_A"][0], "usl_A": c["spec_A"][1], "lsl_B": c["spec_B"][0], "usl_B": c["spec_B"][1],
            "chart": "I-MR", "source": "synthetic",
        })
    return proc, steps, eq, modes, pf, pd.DataFrame(chars)


# ------------------------------------------------------------------ 가상 데이터: 고장·수리·예방 정비
def lognorm(rng, median_sigma, scale=1.0):
    med, sig = median_sigma
    return float(rng.lognormal(math.log(med * scale), sig))


def build_events(syn, eq, modes, tasks=None):
    rng = np.random.default_rng(syn["seed"])
    start = dt.datetime.fromisoformat(syn["start"])
    switch = (dt.datetime.fromisoformat(syn["knowledge_effective"]) - start).total_seconds() / 3600
    period = syn["period_hours"]
    comp = syn["repair_components"]
    fails, repairs, pms = [], [], []
    # 고장 모드 → 수행 작업(비계획). 한 모드에 작업이 여럿이면 첫 작업. 난수를 쓰지 않아 고장 기록은 그대로다.
    do = {}
    if tasks is not None:
        mt = tasks["mode_task"].drop_duplicates("mode_id").merge(tasks["task"][["lcn", "task_code", "met_h"]], on=["lcn", "task_code"])
        do = {r.mode_id: (r.lcn, r.task_code, r.met_h) for r in mt.itertuples()}

    for e in eq.itertuples():
        m = modes[modes.equipment_id == e.equipment_id]
        eta = ram.weibull_eta_from_mean(e.true_mtbf, e.beta)
        c, age = 0.0, 0.0
        ttf = eta * rng.weibull(e.beta)
        next_pm = float(e.pm_interval)
        while c < period:
            to_fail = ttf - age
            if c + to_fail < next_pm:                      # 고장
                c += to_fail
                if c >= period:
                    break
                row = m.iloc[rng.choice(len(m), p=m.alpha.to_numpy() / m.alpha.sum())]
                phase = "after" if (c >= switch and row.tacit) else "before"
                parts = rng.random() < syn["parts_required_probability"]
                rec = {k: lognorm(rng, comp[k][phase], e.repair_scale) for k in mnt.ACTIVE_COMPONENTS}
                rec["detection"] = lognorm(rng, comp["detection"][phase])
                rec["admin_delay"] = lognorm(rng, comp["admin_delay"][phase])
                rec["logistic_delay"] = lognorm(rng, comp["logistic_delay"][phase]) if parts else 0.0
                if not parts:
                    rec["replace"] *= 0.3                  # 부품 교체 없이 조정·청소로 끝난 경우
                ttr = mnt.restoration_time(rec)
                fid = f"FE-{len(fails) + 1:04d}"
                end = min(c + ttr, period)
                fails.append({
                    "failure_id": fid, "equipment_id": e.equipment_id, "mode_id": row.mode_id,
                    "occurred_at": (start + dt.timedelta(hours=c)).isoformat(timespec="minutes"),
                    "t_hours": round(c, 3), "operating_age_h": round(ttf, 3), "line_stop": 1,
                    "phase": phase, "censored": int(c + ttr > period), "source": "synthetic",
                })
                repairs.append({
                    "repair_id": fid.replace("FE", "RE"), "failure_id": fid,
                    **{k: round(rec[k], 3) for k in mnt.DELAY_COMPONENTS + mnt.ACTIVE_COMPONENTS},
                    "active_hours": round(mnt.active_time(rec), 3), "restoration_hours": round(end - c, 3),
                    "parts_replaced": int(parts),
                    "task_lcn": do.get(row.mode_id, ("", "", None))[0], "task_code": do.get(row.mode_id, ("", "", None))[1],
                    "pred_met_h": do.get(row.mode_id, ("", "", None))[2],
                    "knowledge_id": f"KC-{row.mode_id}" if phase == "after" else "",
                    "restored_at": (start + dt.timedelta(hours=end)).isoformat(timespec="minutes"),
                    "source": "synthetic",
                })
                c = end
                age, ttf = 0.0, eta * rng.weibull(e.beta)
            else:                                          # 예방 정비 (수명 나이는 되돌리지 않는다)
                age += next_pm - c
                c = next_pm
                if c >= period:
                    break
                d = float(rng.lognormal(math.log(e.pm_median), syn["pm_sigma"]))
                end = min(c + d, period)
                pms.append({
                    "pm_id": f"PMV-{len(pms) + 1:04d}", "equipment_id": e.equipment_id,
                    "started_at": (start + dt.timedelta(hours=c)).isoformat(timespec="minutes"),
                    "t_hours": round(c, 3), "duration_hours": round(end - c, 3), "source": "synthetic",
                })
                c = end
                next_pm = c + e.pm_interval
    return pd.DataFrame(fails), pd.DataFrame(repairs), pd.DataFrame(pms)


KNOWLEDGE = {
    "FM-UNC-2": ("코일 끝단이 처지거나 풀림 소리가 커지면", "브레이크 패드 마모로 판단", "패드 두께 측정 → 3 mm 이하 교체"),
    "FM-LEV-1": ("레벨러 구동 측 소음이 커지고 손등으로 느끼는 온도가 오르면", "롤 베어링 손상 초기로 판단", "베어링 온도·진동 측정 후 교체 계획 수립"),
    "FM-LEV-2": ("소재 표면에 일정 간격의 줄무늬가 생기면", "롤 표면 흠집 전사로 판단", "줄무늬 간격 ÷ 롤 둘레로 해당 롤 특정 후 연마"),
    "FM-LEV-3": ("교정 후 소재가 한쪽으로 휘면", "롤 간격 조정 기구 풀림으로 판단", "다이얼 게이지로 좌우 간격 측정 후 체결"),
    "FM-FED-2": ("버가 이송 방향 한쪽에만 생기면", "이송 롤 미끄럼에 따른 피치 오차로 판단", "롤 압력 확인 → 롤 표면 탈지 → 시험 이송 10회"),
    "FM-FED-3": ("소재가 금형 입구에서 걸리면", "릴리스 타이밍 불량으로 판단", "크랭크 각도 대비 릴리스 각도 재설정"),
    "FM-PRS-1": ("슬라이드 정지 위치가 평소보다 늦어지면", "클러치·브레이크 마모로 판단", "정지 각도 측정 → 기준 초과 시 즉시 정지·교체"),
    "FM-PRS-2": ("크랭크 축 하우징이 평소보다 뜨거우면", "베어링 과열 초기로 판단", "윤활 상태 확인 → 온도 기록 → 기준 초과 시 정지"),
    "FM-PRS-4": ("과부하 장치가 같은 금형에서 반복 작동하면", "다이 높이 설정 오류 또는 이중 투입으로 판단", "다이 높이·소재 투입 상태 확인 후 재설정"),
    "FM-DIE-1": ("손으로 만졌을 때 절단면이 걸리면", "펀치 마모로 판단", "타수 기준 연마 주기 적용, 버 높이 측정"),
    "FM-DIE-2": ("성형 모서리에 미세 균열이 보이면", "다이 R부 마모로 판단", "R부 확대 검사 → 연마 → 시험 타발"),
}
KNOWLEDGE_P = {
    "PF-01": ("플랜지에 물결 모양이 생기면", "블랭크 홀더 압력 부족으로 판단", "압력 1을 관리 공차 안에서 단계 조정"),
    "PF-05": ("같은 위치에서 터짐이 반복되면", "다이 R부 마모로 판단", "R부 검사·연마 기준표 적용"),
    "PF-06": ("버 높이가 커지는 추세가 보이면", "펀치 마모 진행으로 판단", "타수 기준 교체와 버 높이 점검표 적용"),
}


def build_knowledge(syn):
    eff = syn["knowledge_effective"][:10]
    rows = []
    for mid, (c_if, c_then, c_do) in KNOWLEDGE.items():
        rows.append({"knowledge_id": f"KC-{mid}", "linked_type": "fmeca", "linked_id": mid, "if": c_if, "then": c_then, "do": c_do,
                     "provider": "정비 숙련자 (가정)", "form": "정비 절차", "mttr_targets": "diagnosis;adjust_test;admin_delay",
                     "status": "표준화", "standardized_on": eff, "source": "synthetic"})
    for pid, (c_if, c_then, c_do) in KNOWLEDGE_P.items():
        rows.append({"knowledge_id": f"KC-{pid}", "linked_type": "pfmea", "linked_id": pid, "if": c_if, "then": c_then, "do": c_do,
                     "provider": "성형 숙련 작업자 (가정)", "form": "작업 지침", "mttr_targets": "",
                     "status": "검증", "standardized_on": "", "source": "synthetic"})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 실행
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    syn, pl, fm = load_yaml("synthetic.yaml"), load_yaml("press_line.yaml"), load_yaml("press_line_fmea.yaml")
    profile = load_yaml("profiles/general.yaml")

    print("[실데이터]")
    meas, qual = build_press()
    save(meas, "press_measurement.csv", "kamp", "프레스 타별 가압 시간·압력. " + CITE["kamp_press"])
    save(qual, "press_daily_quality.csv", "kamp", "일자·불량 유형별 불량 수와 생산 수. " + CITE["kamp_press"])
    exp, ts = build_cnc()
    save(exp, "cnc_experiment.csv", "kamp", "CNC 실험 조건과 결과 25회. " + CITE["kamp_cnc"])
    save(ts, "cnc_timeseries.csv", "kamp", "CNC 실험별 축·스핀들 시계열. " + CITE["kamp_cnc"])
    ford = build_ford()
    save(ford, "ford_signal.csv", "kamp", "엔진 진동 파형(정규화)과 정상·이상 레이블. " + CITE["kamp_ford"])

    print("[분석 기준 (가정)]")
    lcn_cfg = load_yaml("press_line_lcn.yaml")
    lcn_t, prior = build_lcn(lcn_cfg)
    save(lcn_t, "lcn.csv", "synthetic", "장비 구성표(LCN): 레벨·상위 조립·수량·기준 고장률, 부품·조립 고장률(가정)")
    proc, steps, eq, modes, pf, chars = build_master(syn, pl, fm, profile, prior, qual)
    save(proc, "process.csv", "synthetic", "시연 공정")
    save(steps, "process_step.csv", "synthetic", "공정 단계")
    items = tk.support_table(load_yaml("press_line_support.yaml"))
    tasks = build_tasks(load_yaml("press_line_tasks.yaml"), lcn_t, modes, lcn_cfg["equipment"], items)
    eq["pred_mct_h"] = eq.equipment_id.map(tk.predicted_mct(tasks["task"]))
    save(eq, "equipment.csv", "synthetic", "장비, 사전 MTBF(LCN 합)·예측 실수리 시간(작업 표)·생성용 MTBF·와이블 형상 모수(가정), AAS 파일")
    save(chars, "characteristic.csv", "synthetic", "관리 특성, 기준 A·B 규격, 최초 AP로 정한 특성 등급")
    save(modes, "fmeca_mode.csv", "synthetic", "장비 고장 모드, α·β, 8 760시간 Cm")
    save(pf, "pfmea.csv", "synthetic", "P-FMEA, AIAG-VDA 양식 34열 + 발생 근거(불량 기록) 연결 열. 고장 모드는 실제 불량 유형")
    save(tasks["task"], "task.csv", "synthetic", "정비 작업(LCN + Task Code): 작업 기능·주기·정비 수준·가동 상태, 연간 빈도, 예측 경과 시간")
    save(tasks["subtask"], "subtask.csv", "synthetic", "세부 작업: 진단·접근·교체·재조립·조정 시험 시간(분)")
    save(tasks["task_part"], "task_part.csv", "synthetic", "작업 투입 부품(작업 키 + 부품 LCN, 수량)")
    save(tasks["mode_task"], "mode_task.csv", "synthetic", "고장 모드 → 정비 작업 연결")
    items["source"] = "synthetic"
    save(items, "support_item.csv", "synthetic", "공구·시험 장비·정비 물자 대장: 공구 LCN·품번·품명·규격·분류·단위·보유 수량·제작사·단가(가정)")
    save(tasks["task_tool"], "task_tool.csv", "synthetic", "작업별 공구·정비 물자(작업 키 + 공구 품번, 수량)")

    print("[가상 데이터]")
    fails, reps, pms = build_events(syn, eq, modes, tasks)
    save(fails, "failure_event.csv", "synthetic", "고장 사건 (와이블)")
    save(reps, "repair_event.csv", "synthetic", "수리 시간 요소 (로그정규), 복구 시간, 적용 지식 카드, 수행 작업(LCN + Task Code)과 예측 작업 시간")
    save(pms, "pm_event.csv", "synthetic", "예방 정비")
    save(build_knowledge(syn), "knowledge_item.csv", "synthetic", "지식 카드 (IF·THEN·DO)")

    pd.DataFrame(manifest).to_csv(OUT / "manifest.csv", index=False, encoding="utf-8-sig")
    print(f"완료: {OUT}")


if __name__ == "__main__":
    main()
