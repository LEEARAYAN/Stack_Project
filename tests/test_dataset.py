"""통합 데이터셋 정합성 검사. 먼저 python scripts/build_dataset.py 를 실행한다."""
from pathlib import Path

import pandas as pd
import pytest

P = Path(__file__).resolve().parents[1] / "data" / "processed"
pytestmark = pytest.mark.skipif(not (P / "manifest.csv").exists(), reason="데이터셋을 아직 만들지 않음")


def load(name):
    return pd.read_csv(P / name)


def test_manifest_matches_files():
    man = load("manifest.csv")
    for row in man.itertuples():
        assert len(load(row.file)) == row.rows


def test_every_table_marks_source():
    for f in load("manifest.csv").file:
        df = load(f)
        assert "source" in df.columns and set(df.source) <= {"kamp", "synthetic"}, f


def test_synthetic_columns_are_not_text():
    """YAML 흐름 표기에서 쉼표가 든 문장을 따옴표 없이 쓰면 문장 일부가 열 이름이 된다(2026.12.17. 발견)."""
    import re
    man = load("manifest.csv")
    for f in man[man.source == "synthetic"].file:
        bad = [c for c in load(f).columns if re.search(r"[가-힣]", c)]
        assert not bad, (f, bad)


def test_press_measurement():
    m = load("press_measurement.csv")
    assert len(m) == 64359
    assert m.production_date.str.startswith("2020-05").all()
    assert m.stroke_no.is_unique and m.measurement_id.is_unique


def test_quality_links_to_production():
    q = load("press_daily_quality.csv")
    assert q.defect_count.sum() == 63
    assert set(q.defect_type) == {1, 2, 3}


def test_foreign_keys():
    eq = set(load("equipment.csv").equipment_id)
    modes = load("fmeca_mode.csv")
    fe, re = load("failure_event.csv"), load("repair_event.csv")
    assert set(modes.equipment_id) <= eq
    assert set(fe.mode_id) <= set(modes.mode_id)
    assert set(re.failure_id) == set(fe.failure_id)
    kc = set(load("knowledge_item.csv").knowledge_id)
    used = set(re.knowledge_id.dropna())
    assert used <= kc


def test_repair_time_composition():
    re = load("repair_event.csv")
    cols = ["detection", "admin_delay", "logistic_delay", "diagnosis", "access", "replace", "reassemble", "adjust_test"]
    full = re[re.restoration_hours > 0]
    total = full[cols].sum(axis=1)
    # 기간 끝에서 잘린 기록만 복구 시간이 요소 합보다 짧다
    assert (total.round(2) >= full.restoration_hours.round(2) - 0.01).all()


def test_knowledge_shortens_restoration():
    fe, re = load("failure_event.csv"), load("repair_event.csv")
    g = fe.merge(re, on="failure_id").groupby("phase").restoration_hours.mean()
    assert g["after"] < g["before"]


def test_characteristic_specs():
    ch = load("characteristic.csv")
    assert (ch.lsl_A < ch.lsl_B).all() and (ch.usl_B < ch.usl_A).all()
