"""데이터셋 목록 화면."""
import streamlit as st

from app.ui import card_title, setup
from core import data

setup("dataset")
st.markdown('<div class="ttl"><b>데이터셋</b></div>', unsafe_allow_html=True)
with st.container(key="card_ds"):
    card_title("목록", "data/processed")
    st.dataframe(data.load("manifest"), hide_index=True, use_container_width=True)
