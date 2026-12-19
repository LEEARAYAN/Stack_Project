"""SPC · 공정 능력 화면 (시안 D, docs/mockups/spc/README.md)."""
from __future__ import annotations

import base64

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from app.ui import C, PLOT_CFG, card_title, layout, setup, tile
from core import data
from core import spc_analysis as A

setup("spc")
md = lambda d: d[5:].replace("-", ".")  # 2020-05-14 → 05.14
TARGET = 1.33


def ppk_bar(v: float, vmax: float = 2.0) -> str:
    """표 칸에 넣는 Ppk 막대(SVG 그림): 값 막대 + 목표 1.33 점선 눈금."""
    w, h, pad = 200, 22, 2
    X = lambda x: pad + (w - 2 * pad) * max(0.0, min(x, vmax)) / vmax
    col = C["sub"] if v >= TARGET else C["mid"]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'<rect x="{pad}" y="{h / 2 - 4}" width="{w - 2 * pad}" height="8" rx="4" fill="{C["work"]}"/>'
           f'<rect x="{pad}" y="{h / 2 - 4}" width="{X(v) - pad:.1f}" height="8" rx="4" fill="{col}"/>'
           f'<line x1="{X(TARGET):.1f}" x2="{X(TARGET):.1f}" y1="2" y2="{h - 2}" stroke="{C["tx"]}" stroke-width="1.5" stroke-dasharray="3 2"/></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


@st.cache_data(show_spinner=False)
def load():
    return data.load("press_measurement"), data.load("characteristic"), data.load("press_daily_quality")


@st.cache_data(show_spinner=False)
def analyze(base: tuple[str, str], limits: str):
    m, ch, _ = load()
    return {r["characteristic_id"]: A.characteristic(m, r, base, limits) for _, r in ch.iterrows()}


@st.cache_data(show_spinner=False)
def extras():
    m, _, q = load()
    return A.relations(m), A.quality(q)


m, ch, q = load()
days = data.production_days(m)
cfg = data.config("press_line")
b0, b1 = (str(v) for v in cfg.get("baseline", [days[0], days[-1]]))

# ── 머리: 제목 · 관리 한계 기준 · 아이콘 단추 ──
h1, h2, h3 = st.columns([6, 2.2, 0.5], vertical_alignment="center")
h1.markdown('<div class="ttl"><b>SPC · 공정 능력</b></div>', unsafe_allow_html=True)
lim = h2.segmented_control("관리 한계", ["관리 한계 · 전체", "관리 한계 · 기준 구간"], default="관리 한계 · 기준 구간", label_visibility="collapsed")
if h3.button("↻", help="다시 계산", key="refresh"):
    st.cache_data.clear()
    st.rerun()

# ── 특성 요약 ──
with st.container(key="card_sum"):
    t1, t2 = st.columns([1, 4], vertical_alignment="center")
    t1.markdown('<div class="ch">특성 요약<small>기준 구간</small></div>', unsafe_allow_html=True)
    base = t2.select_slider("기준 구간", options=days, value=(b0, b1), format_func=md, label_visibility="collapsed")
    R = analyze(tuple(base), "baseline" if lim != "관리 한계 · 전체" else "all")
    keys = list(R)
    rows = []
    for k in keys:
        r = R[k]
        nv = len(r["viol"])
        rows.append({"특성": r["name"], "Ppk": round(r["ppk"], 2), "판정": "✓" if r["ppk"] >= TARGET else "△",
                     "Ppk 막대": ppk_bar(r["ppk"]), "일자별 평균": r["d_mean"], "일자별 표준편차": r["d_sd"],
                     "일자별 Ppk": [max(-1.0, v) for v in r["d_ppk"]], "위반": nv, "위반 막대": nv})
    df = pd.DataFrame(rows)
    vmax = max(1, df["위반"].max())
    sel = st.dataframe(
        df, hide_index=True, use_container_width=True, height=36 * 5 + 2, on_select="rerun", selection_mode="single-row", key="sumtab",
        column_config={
            "Ppk": st.column_config.NumberColumn("Ppk", format="%.2f", width="small",
                help=f"선택한 기준 구간의 Ppk · 공차: 학습용 가정 공차({b0[5:].replace('-', '.')}.~{b1[5:].replace('-', '.')}. 평균 ± 3σ, 고정) · 목표 {TARGET}"),
            "판정": st.column_config.TextColumn("", width=40),
            "Ppk 막대": st.column_config.ImageColumn("", width="medium"),
            "일자별 평균": st.column_config.LineChartColumn("일자별 평균", width="medium"),
            "일자별 표준편차": st.column_config.LineChartColumn("일자별 표준편차", width="medium"),
            "일자별 Ppk": st.column_config.LineChartColumn("일자별 Ppk", width="medium", y_min=-1, y_max=2),
            "위반": st.column_config.NumberColumn("위반", format="%d", width="small"),
            "위반 막대": st.column_config.ProgressColumn("", min_value=0, max_value=int(vmax), format=" ", width="medium"),
        })
picked = sel.selection.rows if sel and sel.selection else []
key = keys[picked[0]] if picked else keys[0]
D = R[key]

# ── 본문 ──
left, right = st.columns([1.5, 1])


def ctrl_chart(vals, L, sub_date, in_base, marks, height, spec=None, y_range=None, note=""):
    """관리도: 위쪽 글자 띠, 기준 구간 이전 음영, 날짜 눈금."""
    n = len(vals)
    x = np.arange(n)
    lo, hi = y_range if y_range else (min(vals.min(), L.lcl), max(vals.max(), L.ucl))
    fig = go.Figure()
    split = int(np.argmax(in_base)) if in_base.any() else n
    if split > 0:
        fig.add_shape(type="rect", x0=-0.5, x1=split - 0.5, y0=0, y1=1, yref="y domain", fillcolor=C["chip"], opacity=.5, line_width=0, layer="below")
        fig.add_annotation(x=0, y=1.0, yref="y domain", text="기준 구간 이전", showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=11))
    fig.add_annotation(x=split, y=1.0, yref="y domain", text="기준 구간", showarrow=False, xanchor="left", yanchor="bottom", font=dict(size=11, color=C["tx"]))
    for v, lab, dash in [(L.ucl, "UCL", "dash"), (L.center, "CL", "solid"), (L.lcl, "LCL", "dash")]:
        if lab == "LCL" and L.lcl <= 0 and y_range and y_range[0] == 0:
            continue
        fig.add_hline(y=v, line=dict(color=C["sub"], width=1, dash=dash))
        fig.add_annotation(x=1, xref="x domain", y=v, text=lab, showarrow=False, xanchor="left", xshift=4, font=dict(size=11))
    fig.add_trace(go.Scatter(x=x, y=np.clip(vals, lo, hi), mode="lines", line=dict(color=C["sub"], width=1),
                             hovertemplate="%{text}<br>%{customdata:.3f}<extra></extra>", text=[md(d) for d in sub_date], customdata=vals))
    mk = np.array(sorted(set(marks)), int)
    if len(mk):
        v = vals[mk]
        inside = (v >= lo) & (v <= hi)
        fig.add_trace(go.Scatter(x=mk[inside], y=v[inside], mode="markers", marker=dict(symbol="square", size=5, color=C["tx"]), hoverinfo="skip"))
        up, dn = mk[v > hi], mk[v < lo]
        fig.add_trace(go.Scatter(x=up, y=[hi] * len(up), mode="markers", marker=dict(symbol="triangle-up", size=7, color=C["tx"]), hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=dn, y=[lo] * len(dn), mode="markers", marker=dict(symbol="triangle-down", size=7, color=C["tx"]), hoverinfo="skip"))
    if spec:
        for v in spec:
            if lo <= v <= hi:
                fig.add_hline(y=v, line=dict(color=C["mid"], width=1.6, dash="dot"))
    if note:
        fig.add_annotation(x=1, xref="x domain", y=1.0, yref="y domain", text=note, showarrow=False, xanchor="right", yanchor="bottom", font=dict(size=11, color=C["tx"]))
    first = [i for i in range(n) if i == 0 or sub_date[i] != sub_date[i - 1]]
    for i in first:
        fig.add_vline(x=i, line=dict(color=C["chip"], width=1), layer="below")
    tv, last = [], -1e9
    for i in first:  # 날짜 글자 겹침 방지: 최소 간격
        if i - last >= n / 22:
            tv.append(i)
            last = i
    layout(fig, height, margin=dict(l=48, r=40, t=22, b=20))
    fig.update_xaxes(range=[-0.5, n - 0.5], tickvals=tv, ticktext=[md(sub_date[i]) for i in tv], tickfont=dict(size=10.5))
    ticks = [v for v in (L.lcl, L.center, L.ucl) if lo <= v <= hi]  # 세로 눈금 = 관리 한계 값
    fig.update_yaxes(range=[lo, hi], tickvals=ticks, tickformat=".1f")
    return fig


def shade(v: float, mx: float) -> str:
    """명암 한 방향: 0 → 옅은 바탕, 최댓값 → 짙은 회색."""
    if not v:
        return C["cell"]
    t = 0.15 + 0.85 * min(1.0, v / mx)
    a, b = (0xCF, 0xD4, 0xDA), (0x23, 0x26, 0x2B)
    return "rgb(" + ",".join(str(round(x + (y - x) * t)) for x, y in zip(a, b)) + ")"


def heat_fig(z, rows, cols, height, left=124):
    """둥근 칸 히트맵: 행마다 막대(모서리 4 px)를 칸으로 쓰고, 숫자는 칸 세로·가로 중앙."""
    z = np.asarray(z, float)
    mx = max(1.0, z.max())
    nr, nc = z.shape
    fig = go.Figure()
    for j in range(nr):
        vals = z[j]
        fig.add_trace(go.Bar(
            x=list(range(nc)), y=[0.84] * nc, base=[nr - 1 - j + 0.08] * nc, width=0.88,
            marker=dict(color=[shade(v, mx) for v in vals], cornerradius=4, line_width=0),
            text=["" if v == 0 else f"{int(v)}" for v in vals], textposition="inside", insidetextanchor="middle", textangle=0,
            textfont=dict(size=10.5, color=[C["bg"] if v / mx > .45 else C["tx"] for v in vals]), constraintext="none", hoverinfo="skip"))
    layout(fig, height, margin=dict(l=left, r=4, t=4, b=20), barmode="overlay", bargap=0)
    tv, last = [], -1e9
    for i in range(nc):  # 날짜 글자 겹침 방지
        if i - last >= max(1, nc / 18):
            tv.append(i)
            last = i
    fig.update_xaxes(range=[-0.5, nc - 0.5], tickvals=tv, ticktext=[cols[i] for i in tv], tickfont=dict(size=10))
    fig.update_yaxes(range=[0, nr], tickvals=[nr - 1 - j + 0.5 for j in range(nr)], ticktext=rows, tickfont=dict(color=C["tx"]))
    return fig


with left:
    w = D["X"].ucl - D["X"].center
    rng = (D["X"].center - 2.6 * w, D["X"].center + 2.6 * w)
    r1 = [v["index"] for v in D["viol"] if v["rule"] == 1]
    with st.container(key="card_x"):
        card_title(f"X̄ 관리도 · {D['name']}")
        if D["resolution"]["warn"]:
            st.markdown(f'<span class="warn">측정 분해능 부족 · 값 {D["resolution"]["n_unique"]}종 · 간격 {D["resolution"]["step"]:g}</span>', unsafe_allow_html=True)
        st.plotly_chart(ctrl_chart(D["means"], D["X"], D["sub_date"], D["in_base_sub"], r1, 254 if not D["resolution"]["warn"] else 230,
                                   spec=(D["lsl"], D["usl"]), y_range=rng, note=f"부분군 n = {A.N_SUB} · {A.STEP}타 간격"), config=PLOT_CFG, use_container_width=True)
    with st.container(key="card_r"):
        card_title("R 관리도")
        rm = [i for i, v in enumerate(D["ranges"]) if v > D["R"].ucl]
        st.plotly_chart(ctrl_chart(D["ranges"], D["R"], D["sub_date"], D["in_base_sub"], rm, 146, y_range=(0, max(D["R"].ucl * 1.6, D["R"].ucl + 1))),
                        config=PLOT_CFG, use_container_width=True)
    with st.container(key="card_h"):
        card_title("일자별 규칙 위반")
        z = np.array([h[1:] for h in D["heat"]]).T
        st.plotly_chart(heat_fig(z, ["R1 관리 한계 이탈", "R2 2σ 밖 2/3", "R3 1σ 밖 4/5", "R4 한쪽 9점", "R5 1σ 안 15점"], [md(h[0]) for h in D["heat"]], 150),
                        config=PLOT_CFG, use_container_width=True)

with right:
    nv = len(D["viol"])
    st.markdown('<div class="tiles">' +
                tile("Ppk", f"{D['ppk']:.2f}<small> / {TARGET:.2f}</small>", "", D["ppk"] / 2, TARGET / 2) +
                tile("규칙 위반", f"{nv:,}".replace(",", " ") + f"<small> / {len(D['means']):,}</small>".replace(",", " "), "", nv / len(D["means"])) +
                tile("Cwk", f"{D['cwk']:.2f}", "", D["cwk"] / 2, TARGET / 2) +
                tile("정규성", "정규" if D["normal"] else "비정규") + "</div>", unsafe_allow_html=True)
    rel, qual = extras()
    c1, c2 = st.columns([1.4, 1])
    with c1, st.container(key="card_d"):
        card_title("분포", f"n = {D['n']:,}".replace(",", " "))
        e = D["edges"]
        ym = max(D["kde"].max(), D["npdf"].max()) * 1.08
        fig = go.Figure()
        fig.add_trace(go.Bar(x=(e[:-1] + e[1:]) / 2, y=np.minimum(D["dens"], ym), width=(e[1] - e[0]) * .85, marker=dict(color=C["chip"], cornerradius=2), hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=D["grid"], y=D["npdf"], mode="lines", line=dict(color=C["mid"], width=1.6, dash="dash"), name="정규 분포", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=D["grid"], y=D["kde"], mode="lines", line=dict(color=C["tx"], width=2), name="실제 분포", hoverinfo="skip"))
        for v, lab in [(D["lsl"], "LSL"), (D["usl"], "USL")]:
            fig.add_vline(x=v, line=dict(color=C["sub"], width=1.4, dash="dot"))
        mean_r = D["mean"] >= D["median"]
        fig.add_vline(x=D["mean"], line=dict(color=C["tx"], width=1.4))
        fig.add_vline(x=D["median"], line=dict(color=C["tx"], width=1.4, dash="dot"))
        fig.add_annotation(x=D["mean"], y=1.0, yref="y domain", text=f"평균 {D['mean']:.1f}", showarrow=False, xanchor="left" if mean_r else "right", xshift=3 if mean_r else -3, yanchor="bottom", font=dict(color=C["tx"]))
        fig.add_annotation(x=D["median"], y=1.0, yref="y domain", text=f"중앙값 {D['median']:.1f}", showarrow=False, xanchor="right" if mean_r else "left", xshift=-3 if mean_r else 3, yanchor="bottom", font=dict(color=C["tx"]))
        fig.add_annotation(x=1, xref="paper", y=1 + 56 / (214 - 58 - 22), yref="paper", yanchor="top", xanchor="right", showarrow=False, align="right",
                           text=f"왜도 <b>{D['skew']:.2f}</b><br>첨도 <b>{D['kurt']:.2f}</b>", font=dict(size=11.5))
        layout(fig, 214, margin=dict(l=8, r=8, t=58, b=22), showlegend=True,
               legend=dict(orientation="v", x=0, y=1.0, yref="container", yanchor="top", font=dict(size=11), bgcolor="rgba(0,0,0,0)", traceorder="reversed"))
        fig.data[0].showlegend = False
        fig.update_yaxes(range=[0, ym], showticklabels=False)
        fig.update_xaxes(tickvals=[D["lsl"], D["usl"]], ticktext=[f"LSL {D['lsl']:.1f}", f"USL {D['usl']:.1f}"], range=[e[0], e[-1]])
        st.plotly_chart(fig, config=PLOT_CFG, use_container_width=True)
    with c2, st.container(key="card_g"):
        card_title("특성 관계", "선형 회귀")
        fig = make_subplots(rows=1, cols=2, horizontal_spacing=.16)
        for col, (k, xn, yn, eq) in enumerate([("p1", "가압 시간", "압력 1", f"y = {rel['p1']['slope']:.3f}x + {rel['p1']['icpt']:.2f}"),
                                                ("p5", "압력 1 + 압력 2", "압력 합계", f"y = {rel['p5']['b1']:.2f}x₁ + {rel['p5']['b2']:.2f}x₂")], start=1):
            r = rel[k]
            fig.add_trace(go.Scatter(x=r["x"], y=r["y"], mode="markers", marker=dict(size=4, color=C["sub"], opacity=.5), hoverinfo="skip"), row=1, col=col)
            xs = np.array([r["x"].min(), r["x"].max()])
            ys = r["slope"] * xs + r["icpt"] if k == "p1" else xs + r["b0"]
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C["tx"], width=1.6), hoverinfo="skip"), row=1, col=col)
            fig.add_annotation(x=0, y=1.0, xref=f"x{col if col > 1 else ''} domain", yref="paper", yanchor="bottom", xanchor="left", showarrow=False,
                               text=f"<b>{eq}</b><br>R² {r['r2']:.3f}", align="left", font=dict(color=C["tx"], size=11), yshift=6)
            fig.update_xaxes(title_text=xn, showticklabels=False, row=1, col=col, title_font=dict(size=11))
            fig.update_yaxes(title_text=yn, showticklabels=False, row=1, col=col, title_font=dict(size=11), title_standoff=2)
        layout(fig, 214, margin=dict(l=18, r=6, t=48, b=26))
        fig.update_layout(plot_bgcolor=C["cell"])
        st.plotly_chart(fig, config=PLOT_CFG, use_container_width=True)
    with st.container(key="card_p"):
        p1, p2 = st.columns([3.6, 1], vertical_alignment="center")
        with p1:
            card_title("불량률", "일 단위 · %")
            x = list(range(len(qual["dates"])))
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=x, y=qual["p"], mode="lines", fill="tozeroy", fillcolor="rgba(154,160,168,.45)", line=dict(color=C["tx"], width=1.4),
                                     hovertemplate="%{text}<br>%{y:.3f} %<extra></extra>", text=[md(d) for d in qual["dates"]]))
            fig.add_trace(go.Scatter(x=x, y=qual["ucl"], mode="lines", line=dict(color=C["sub"], width=1, dash="dash"), hoverinfo="skip"))
            fig.add_hline(y=qual["cl"], line=dict(color=C["sub"], width=1))
            out = [i for i in x if qual["p"][i] > qual["ucl"][i]]
            fig.add_trace(go.Scatter(x=out, y=[qual["p"][i] for i in out], mode="markers", marker=dict(symbol="square", size=6, color=C["tx"]), hoverinfo="skip"))
            for v, lab in [(qual["cl"], "CL"), (qual["ucl"][-1], "UCL")]:
                fig.add_annotation(x=1, xref="x domain", y=v, text=lab, showarrow=False, xanchor="left", xshift=8)
            layout(fig, 176, margin=dict(l=40, r=40, t=8, b=20))
            tv = x[::3]
            fig.update_xaxes(tickvals=tv, ticktext=[md(qual["dates"][i]) for i in tv], tickfont=dict(size=10))
            fig.update_yaxes(tickvals=[0, qual["cl"], max(qual["ucl"])], tickformat=".2f")
            st.plotly_chart(fig, config=PLOT_CFG, use_container_width=True)
        with p2:
            card_title("불량 유형 구성")
            bt = qual["by_type"]
            tot = sum(bt.values())
            fig = go.Figure()
            shades = [C["sub"], C["mid"], C["chip"]]
            for i, (k, v) in enumerate(reversed(list(bt.items()))):
                j = len(bt) - 1 - i
                fig.add_trace(go.Bar(x=[0], y=[v], width=.5, marker=dict(color=shades[j], cornerradius=5), hoverinfo="skip"))
            yb = 0
            for i, (k, v) in enumerate(reversed(list(bt.items()))):
                fig.add_annotation(x=0.32, y=yb + v / 2, text=f"<b>{k.replace(' 발생', '')}</b><br>{int(v)}개 · {round(100 * v / tot)} %", showarrow=False, xanchor="left", align="left", font=dict(color=C["tx"], size=11))
                yb += v
            layout(fig, 176, margin=dict(l=0, r=0, t=4, b=4), barmode="stack", bargap=0)
            fig.update_xaxes(range=[-0.3, 1.2], showticklabels=False)
            fig.update_yaxes(showticklabels=False)
            st.plotly_chart(fig, config=PLOT_CFG, use_container_width=True)
    with st.container(key="card_q"):
        card_title("일자별 불량 유형", "개")
        st.plotly_chart(heat_fig(qual["heat"], [c.replace(" 발생", "") for c in qual["heat_cols"]], [md(d) for d in qual["heat_days"]], 112, left=44),
                        config=PLOT_CFG, use_container_width=True)
