"""Streamlit 진입점. 화면은 app/views/에 두고 왼쪽 아이콘 막대로 이동한다.

실행: streamlit run app/Home.py   (pip install -e .[app] 필요)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="RAM·FMECA·P-FMEA·SPC 통합 관리", layout="wide", initial_sidebar_state="collapsed")

pages = [
    st.Page(str(ROOT / "app" / "views" / "spc.py"), title="SPC · 공정 능력", url_path="spc", default=True),
    st.Page(str(ROOT / "app" / "views" / "dataset.py"), title="데이터셋", url_path="dataset"),
]
st.navigation(pages, position="hidden").run()
