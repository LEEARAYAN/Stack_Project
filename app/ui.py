"""화면 공용: 색, 스타일, 왼쪽 아이콘 막대, Plotly 기본 배치 (docs/ui-design.md).

- 회색 톤만 쓴다. 화면 글자는 명사형, 화면 이동은 아이콘 단추.
- 기준 화면 FHD 1 920 × 1 080.
"""
from __future__ import annotations

import streamlit as st

C = dict(tx="#16181C", sub="#454B54", mid="#9AA0A8", chip="#CFD4DA", work="#D7DCE1", rib="#E3E7EB", bg="#ECEFF2", cell="#DDE1E5")
FONT = "Segoe UI, Malgun Gothic, sans-serif"

# 왼쪽 아이콘 막대: (주소, 이름, SVG 내용). 주소가 None이면 아직 없는 화면.
NAV = [
    (None, "공정 개요", '<rect x="3" y="9" width="5" height="6" rx="1.5"/><rect x="16" y="9" width="5" height="6" rx="1.5"/><path d="M8 12h8M13 9.5l2.5 2.5-2.5 2.5"/>'),
    (None, "RAM 분석", '<path d="M4 16a8 8 0 0 1 16 0"/><path d="M12 16l4-5"/><path d="M4 19h16"/>'),
    (None, "FMECA", '<rect x="4" y="4" width="16" height="16" rx="2.5"/><path d="M4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16"/>'),
    (None, "P-FMEA", '<rect x="4" y="3.5" width="16" height="17" rx="2.5"/><path d="M8 8.5h8M8 12h8M8 15.5h5"/>'),
    (None, "지식 관리", '<rect x="5" y="3.5" width="14" height="17" rx="2.5"/><path d="M9 3.5v6l2-1.5 2 1.5v-6"/>'),
    ("spc", "SPC · 공정 능력", '<path d="M3 19h18"/><path d="M4 15l4-5 4 3 4-6 4 4"/><path d="M3 6h18" stroke-dasharray="2 2.5"/>'),
    ("dataset", "데이터셋", '<rect x="3.5" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="13" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="3.5" y="13" width="7.5" height="7.5" rx="2"/><rect x="13" y="13" width="7.5" height="7.5" rx="2"/>'),
]

CSS = f"""
<style>
html, body, .stApp {{ font-family: {FONT}; font-variant-numeric: tabular-nums; }}
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display:none; }}
.block-container {{ padding: 8px 18px 0 94px !important; max-width: none !important; }}
[data-testid="stVerticalBlock"] {{ gap: 10px; }}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {{ border-radius: 12px; }}
div[data-testid="stVerticalBlockBorderWrapper"][data-border="true"], .stVerticalBlock .st-key-card {{ background:{C['rib']}; border:none !important; border-radius:12px; }}
[class*="st-key-card"] {{ background:{C['rib']}; border-radius:12px; padding:10px 14px !important; }}
.navbar {{ position:fixed; left:0; top:12px; bottom:12px; width:76px; background:{C['rib']}; border-radius:0 14px 14px 0; padding:12px 16px; display:flex; flex-direction:column; gap:8px; z-index:1000; }}
.navbar a {{ width:44px; height:44px; border-radius:8px; display:flex; align-items:center; justify-content:center; color:{C['sub']}; }}
.navbar a.on {{ background:{C['chip']}; color:{C['tx']}; }}
.navbar a.off {{ opacity:.45; pointer-events:none; }}
.navbar svg {{ width:22px; height:22px; fill:none; stroke:currentColor; stroke-width:1.7; stroke-linecap:round; stroke-linejoin:round; }}
.ttl {{ display:flex; align-items:baseline; gap:14px; height:32px; }}
.ttl b {{ font-size:19px; font-weight:600; color:{C['tx']}; }}
.ttl span {{ color:{C['sub']}; font-size:13px; }}
.ch {{ font-size:13.5px; font-weight:600; color:{C['tx']}; margin:0 0 2px; display:flex; gap:10px; align-items:baseline; }}
.ch small {{ font-weight:400; color:{C['sub']}; font-size:12px; }}
.tiles {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }}
.tile {{ background:{C['rib']}; border-radius:10px; padding:10px 14px; display:flex; flex-direction:column; gap:2px; }}
.tile .l {{ color:{C['sub']}; font-size:12px; }} .tile .v {{ font-size:28px; font-weight:600; line-height:1.15; color:{C['tx']}; }}
.tile .s {{ color:{C['sub']}; font-size:11.5px; min-height:16px; }}
.tile .v small {{ font-size:16px; font-weight:500; color:{C['sub']}; }}
.meter {{ position:relative; height:6px; border-radius:3px; background:{C['chip']}; margin-top:6px; }}
.meter i {{ position:absolute; left:0; top:0; bottom:0; border-radius:3px; background:{C['sub']}; }}
.meter b {{ position:absolute; top:-3px; width:2px; height:12px; background:{C['tx']}; }}
.warn {{ display:inline-flex; align-items:center; gap:6px; background:{C['chip']}; border-radius:6px; padding:2px 8px; font-size:12px; color:{C['tx']}; }}
div[data-testid="stSelectSlider"] {{ padding-top:0; }}
</style>
"""


def setup(active: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    links = []
    for i, (path, name, svg) in enumerate(NAV):
        if i == len(NAV) - 1:
            links.append('<div style="flex:1"></div>')
        cls = "on" if path == active else ("off" if path is None else "")
        href = f"/{path}" if path else "#"
        links.append(f'<a class="{cls}" href="{href}" target="_self" title="{name}"><svg viewBox="0 0 24 24">{svg}</svg></a>')
    st.markdown('<div class="navbar">' + "".join(links) + "</div>", unsafe_allow_html=True)


def card_title(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="ch">{title}<small>{sub}</small></div>', unsafe_allow_html=True)


def tile(label: str, value: str, sub: str = "", ratio: float | None = None, target: float | None = None) -> str:
    meter = '<div class="meter" style="background:transparent"></div>'
    if ratio is not None:
        tick = f'<b style="left:{target * 100:.1f}%"></b>' if target is not None else ""
        meter = f'<div class="meter"><i style="width:{max(0, min(1, ratio)) * 100:.1f}%"></i>{tick}</div>'
    return f'<div class="tile"><span class="l">{label}</span><span class="v">{value}</span><span class="s">{sub or "&nbsp;"}</span>{meter}</div>'


def layout(fig, height: int, **kw):
    """Plotly 공통 배치: 투명 바탕, 회색 글자, 좁은 여백."""
    kw.setdefault("showlegend", False)
    fig.update_layout(height=height, margin=kw.pop("margin", dict(l=48, r=44, t=24, b=24)), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, size=11, color=C["sub"]),
                      hoverlabel=dict(bgcolor=C["tx"], font_color=C["bg"], bordercolor=C["tx"]), **kw)
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="")
    fig.update_yaxes(showgrid=False, zeroline=False, showline=False, ticks="")
    return fig


PLOT_CFG = {"displayModeBar": False}
