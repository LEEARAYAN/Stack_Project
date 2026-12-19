"""화면 자동 시험 (streamlit.testing.v1.AppTest). 화면을 실제로 실행해 오류와 핵심 글자를 확인한다."""
import pytest

from core import data

st_testing = pytest.importorskip("streamlit.testing.v1")
pytestmark = pytest.mark.skipif(not (data.PROCESSED / "manifest.csv").exists(), reason="데이터셋 없음")

SPC = str(data.ROOT / "app" / "views" / "spc.py")


def _texts(at) -> str:
    return " ".join(m.value for m in at.markdown)


def _run(path=SPC):
    at = st_testing.AppTest.from_file(path, default_timeout=120)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_spc_renders_default():
    at = _run()
    t = _texts(at)
    assert "SPC · 공정 능력" in t
    assert "X̄ 관리도 · 가압 시간" in t  # 첫 선택 특성 = 가압 시간
    assert "Ppk" in t and "비정규" in t
    assert "/ 1.33" in t and "/ 644" in t  # 타일: 값 / 목표, 위반 / 부분군 수
    assert len(at.get("plotly_chart")) == 8  # X̄, R, 규칙 위반, 분포, 특성 관계, 불량률, 불량 유형 구성, 일자별 불량 유형


def test_spc_whole_period_baseline():
    at = _run()
    at.select_slider[0].set_value(("2020-05-04", "2020-05-29")).run()
    assert not at.exception


def test_spc_limits_all():
    at = _run()
    at.button_group[0].set_value("관리 한계 · 전체").run()
    assert not at.exception
    assert at.button_group[0].value == "관리 한계 · 전체"


def test_dataset_page():
    at = _run(str(data.ROOT / "app" / "views" / "dataset.py"))
    assert len(at.dataframe) == 1
