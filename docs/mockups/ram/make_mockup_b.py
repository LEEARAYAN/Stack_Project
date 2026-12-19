"""RAM 화면 시안 B (조립체 단위 보기) HTML 생성. 값은 data/processed 가상 데이터에서 읽는다.

시안 A에 대한 사용자 의견(2026.12.18.) 반영
- 기여율 막대와 % 숫자를 한 칸으로 붙임, LCN 칸 넓힘(최대 7자리 이상)
- 조립체를 골라서 보는 구조. 위쪽에 조립체 설명·조립체 MTBF·조립체 MTTR·장비 전체 Ao
- 부품 MTBF와 할당 사유를 표에 직접 표시
- 예측·실측 작업 시간 비교 그래프는 뺌. 작업 시간은 Task Code 옆에만 두고, 공구·투입 부품·주의 사항·예비 절차·차후 절차를 보임(절차는 참조만, 시간 없음)
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core import ram, task as tk  # noqa: E402

D = ROOT / "data" / "processed"
SEL_EQ, SEL_ASSY = "EQ-PRS", "PAB"

eq = pd.read_csv(D / "equipment.csv")
lcn = pd.read_csv(D / "lcn.csv", dtype={"note": str, "desc": str, "basis": str}).fillna({"desc": "", "note": "", "basis": ""})
task = pd.read_csv(D / "task.csv").fillna({"tools": "", "caution": "", "pre_proc": "", "post_proc": ""})
tpart = pd.read_csv(D / "task_part.csv")
ttool = pd.read_csv(D / "task_tool.csv")
sitem = pd.read_csv(D / "support_item.csv").set_index("part_no")
fe = pd.read_csv(D / "failure_event.csv")
rep = pd.read_csv(D / "repair_event.csv").merge(fe[["failure_id", "equipment_id"]], on="failure_id")
pm = pd.read_csv(D / "pm_event.csv")
NAMES = {"EQ-UNC": "언코일러", "EQ-LEV": "레벨러", "EQ-FED": "NC 롤 피더", "EQ-PRS": "기계식 프레스", "EQ-DIE": "프레스 금형"}
name_of = dict(zip(lcn.lcn, lcn.name))


def sp(v, d=0):
    return f"{v:,.{d}f}".replace(",", " ")


def ao(e):
    r, p = rep[rep.equipment_id == e], pm[pm.equipment_id == e]
    return ram.metrics_from_records(r.restoration_hours, r.active_hours, r.admin_delay, r.logistic_delay, p.duration_hours).operational


amct = tk.assembly_mct(task)
code = eq.set_index("equipment_id").lcn[SEL_EQ]
E = lcn[lcn.lcn.str.startswith(code)]
A = E[E.level == 2]
sel = E[E.lcn == SEL_ASSY].iloc[0]
eq_ao = ao(SEL_EQ)

# 위쪽: 장비 칩
chips = "".join(f'<span class="{"on" if e == SEL_EQ else ""}">{NAMES[e]}</span>' for e in eq.equipment_id)

# 조립체 목록
arows = []
for r in A.itertuples():
    m = amct.get(r.lcn)
    on = " on" if r.lcn == SEL_ASSY else ""
    arows.append(f"""<tr class="{on.strip()}"><td class="mono lc">{r.lcn}</td><td class="nm">{r.name}</td>
      <td class="n">{sp(r.assy_mtbf_h)}</td><td class="n">{"—" if m is None or pd.isna(m) else f"{m:.2f}"}</td>
      <td><div class="sh"><div class="bar"><i style="width:{r.share*100:.1f}%"></i></div><b>{r.share*100:.1f}</b></div></td>
      <td><span class="tic"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></span></td></tr>""")

# 선택 조립체의 부품
P = E[(E.lcn.str.startswith(SEL_ASSY)) & (E.level == 3)]
prow = []
for r in P.itertuples():
    share_in = r.lambda_contrib / sel.lambda_total
    prow.append(f"""<tr><td class="mono lc">{r.lcn}</td><td class="nm">{r.name}<small>{r.part_no}</small></td><td class="n">{r.qty}</td>
      <td class="n big">{sp(r.part_mtbf_h)}</td><td class="n">{r.lambda_h*1e6:.1f}</td>
      <td><div class="sh"><div class="bar"><i style="width:{share_in*100:.1f}%"></i></div><b>{share_in*100:.1f}</b></div></td>
      <td class="bs">{r.basis}</td></tr>""")

# 선택 조립체의 작업
T = task[task.lcn.str.startswith(SEL_ASSY) & ~task.support]
cards = []
for t in T.itertuples():
    kind = "계획" if t.scheduled else "비계획"
    freq = f"{t.annual_freq:.2f}회/년"
    parts = tpart[(tpart.lcn == t.lcn) & (tpart.task_code == t.task_code)]
    ptxt = " · ".join(f'<span class="mono">{p.part_lcn}</span> {name_of[p.part_lcn]} × {p.qty}' for p in parts.itertuples()) or "—"
    def refs(s):
        out = []
        for q in filter(None, s.split(";")):
            ql, qc = q.split(" ")
            qn = task[(task.lcn == ql) & (task.task_code == qc)].name.iloc[0]
            out.append(f'<span class="pq"><span class="mono">{ql} {qc}</span> {qn}</span>')
        return "".join(out) or "—"
    tl = ttool[(ttool.lcn == t.lcn) & (ttool.task_code == t.task_code)]
    tools = "".join(f'<span class="tg"><span class="mono">{x.tool_part_no}</span> {sitem.loc[x.tool_part_no, "name"]} {sitem.loc[x.tool_part_no, "spec"]} × {x.qty:g}</span>'
                    for x in tl.itertuples())
    cards.append(f"""<div class="tc"><div class="th"><span class="mono code">{t.lcn} · {t.task_code}</span><span class="tn">{t.name}</span>
      <span class="kd">{kind}</span><span class="tm"><b>{t.met_h:.2f}</b> h</span><span class="fq">{freq}</span>
      <span class="tic"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></span></div>
      <div class="tr"><span class="k">공구</span><div class="tags">{tools or "—"}</div></div>
      <div class="tr"><span class="k">투입 부품</span><div>{ptxt}</div></div>
      <div class="tr"><span class="k">주의 사항</span><div>{t.caution or "—"}</div></div>
      <div class="tr"><span class="k">예비 절차</span><div class="tags">{refs(t.pre_proc)}</div></div>
      <div class="tr"><span class="k">차후 절차</span><div class="tags">{refs(t.post_proc)}</div></div></div>""")

ICON = {
    "line": '<rect x="3" y="9" width="5" height="6" rx="1.5"/><rect x="16" y="9" width="5" height="6" rx="1.5"/><path d="M8 12h8"/>',
    "spc": '<path d="M3 17l5-6 4 3 6-8 3 4"/>',
    "ram": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 15v-3M12 15V9M16 15v-5"/>',
    "fmea": '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 10h16M10 10v9"/>',
    "data": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3 3 7 3s7-1.3 7-3V6"/>',
}
nav = "".join(f'<div class="ib{" on" if k == "ram" else ""}"><svg viewBox="0 0 24 24">{v}</svg></div>' for k, v in ICON.items())
m_sel = amct.get(SEL_ASSY)

html = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>RAM 시안 B</title><style>
:root{{--bg:#ECEFF2;--work:#D7DCE1;--rib:#E3E7EB;--chip:#CFD4DA;--tx:#16181C;--sub:#454B54;--mid:#9AA0A8;--sel:#323439;--line:rgba(0,0,0,.14)}}
*{{box-sizing:border-box;margin:0;padding:0}}html,body{{width:1920px;height:1080px;overflow:hidden}}
body{{background:var(--bg);color:var(--tx);font-family:"Segoe UI","Malgun Gothic",sans-serif;font-size:13px;font-variant-numeric:tabular-nums}}
.app{{display:grid;grid-template-columns:76px 1fr;grid-template-rows:56px 1fr;height:1080px}}
.top{{grid-column:1/3;background:var(--rib);display:flex;align-items:center;padding:0 20px;gap:16px;border-bottom:1px solid var(--line)}}
.top .t{{font-size:18px;font-weight:600}}.top .per{{color:var(--sub)}}.spc{{flex:1}}
.nav{{background:var(--rib);margin:12px 0;border-radius:0 14px 14px 0;padding:12px 14px;display:flex;flex-direction:column;gap:8px}}
.ib{{width:44px;height:44px;border-radius:8px;display:flex;align-items:center;justify-content:center;color:var(--sub)}}.ib.on{{background:var(--chip);color:var(--tx)}}
.ib svg{{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.ic{{width:32px;height:32px;border-radius:4px;display:inline-flex;align-items:center;justify-content:center;color:var(--sub);border:1px solid var(--line)}}
.ic svg{{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round}}
.tic{{width:24px;height:24px;border-radius:6px;display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);color:var(--sub)}}
.tic svg{{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.chips{{display:flex;gap:8px}}.chips span{{border:1px solid var(--line);border-radius:16px;padding:4px 13px;color:var(--sub);font-size:12.5px}}
.chips span.on{{border:2px solid var(--sel);color:var(--tx);font-weight:600;padding:3px 12px}}
.main{{padding:14px 18px;display:grid;grid-template-rows:112px 1fr;gap:12px;min-height:0}}
.head{{display:grid;grid-template-columns:1fr 230px 230px 230px;gap:12px}}
.tile{{background:var(--rib);border-radius:10px;padding:12px 16px;display:flex;flex-direction:column;gap:4px}}
.tile .l{{color:var(--sub);font-size:12px}}.tile .v{{font-size:30px;font-weight:600;line-height:1.1}}.tile .v i{{font-style:normal;font-size:14px;font-weight:400;color:var(--sub);margin-left:4px}}
.tile .s{{color:var(--sub);font-size:11.5px}}.tile.d .nmh{{font-size:18px;font-weight:600}}.tile.d .nmh .mono{{font-size:15px;color:var(--sub);margin-right:10px}}
.tile.d .ds{{font-size:13.5px;line-height:1.5;margin-top:2px}}.tile.eqw{{border:2px solid var(--sel)}}
.body{{display:grid;grid-template-columns:600px 1fr;gap:12px;min-height:0}}
.card{{background:var(--rib);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;min-height:0}}
.card h3{{font-size:13.5px;font-weight:600;margin-bottom:6px;display:flex;gap:10px;align-items:center}}.card h3 small{{font-weight:400;color:var(--sub);font-size:12px}}
.col{{display:grid;grid-template-rows:auto 1fr;gap:12px;min-height:0}}
table{{width:100%;border-collapse:collapse}}th{{color:var(--sub);font-weight:400;font-size:12px;text-align:left;padding:2px 8px 5px;white-space:nowrap}}
td{{padding:0 8px;border-top:1px solid var(--line);height:44px;vertical-align:middle}}th.n,.n{{text-align:right;white-space:nowrap}}
.mono{{font-family:Consolas,"Segoe UI",monospace;font-size:12.5px}}.lc{{width:96px}}
tr.on td{{background:var(--work)}}tr.on td:first-child{{box-shadow:inset 3px 0 0 var(--sel)}}
.nm{{font-weight:600;white-space:nowrap}}.nm small{{display:block;font-weight:400;color:var(--sub);font-size:11px}}.big{{font-size:15px;font-weight:600}}
.sh{{display:flex;align-items:center;gap:6px}}.sh b{{font-weight:600}}
.bar{{height:8px;border-radius:4px;background:var(--chip);width:110px}}.bar i{{display:block;height:8px;border-radius:4px;background:var(--sub)}}
.bs{{color:var(--sub);font-size:12px;line-height:1.45;padding:6px 8px}}
.tc{{border-top:1px solid var(--line);padding:10px 4px 12px}}.th{{display:flex;align-items:center;gap:14px;margin-bottom:8px}}
.code{{background:var(--chip);border-radius:4px;padding:3px 8px;font-size:13px}}.tn{{font-weight:600;font-size:14.5px}}.kd{{color:var(--sub);border:1px solid var(--line);border-radius:4px;padding:1px 8px;font-size:12px}}
.tm{{margin-left:auto;color:var(--sub)}}.tm b{{color:var(--tx);font-size:16px}}.fq{{color:var(--sub);width:90px;text-align:right}}
.tr{{display:grid;grid-template-columns:84px 1fr;gap:10px;padding:4px 0;align-items:start;line-height:1.5}}.tr .k{{color:var(--sub);font-size:12px;padding-top:2px}}
.tags{{display:flex;flex-wrap:wrap;gap:6px}}.tg{{border:1px solid var(--line);border-radius:16px;padding:1px 10px;font-size:12px}}
.pq{{background:var(--work);border-radius:6px;padding:2px 10px;font-size:12.5px}}
.foot{{margin-top:auto;color:var(--sub);font-size:11.5px;padding-top:6px}}
</style></head><body><div class="app">
<div class="top"><span class="t">RAM · 조립체</span><div class="chips">{chips}</div><span class="spc"></span>
<span class="per">2020.05.04.~2021.05.04. · 연간 8 760시간</span>
<span class="ic"><svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/></svg></span></div>
<div class="nav">{nav}</div>
<div class="main">
<div class="head">
 <div class="tile d"><div class="nmh"><span class="mono">{SEL_ASSY}</span>{sel["name"]}</div><div class="ds">{sel["desc"]}</div>
   <div class="s">상위 {NAMES[SEL_EQ]} · 부품 {len(P)}종 · 장비 고장률의 {sel["share"]*100:.1f} %</div></div>
 <div class="tile"><span class="l">조립체 MTBF</span><span class="v">{sp(sel["assy_mtbf_h"])}<i>h</i></span></div>
 <div class="tile"><span class="l">조립체 MTTR</span><span class="v">{"—" if m_sel is None else f"{m_sel:.2f}"}<i>h</i></span></div>
 <div class="tile eqw"><span class="l">장비 Ao · {NAMES[SEL_EQ]} 전체</span><span class="v">{eq_ao*100:.1f}<i>%</i></span></div>
</div>
<div class="body">
<div class="card"><h3>조립체<small>{NAMES[SEL_EQ]} · MTBF·MTTR h · 기여율 %</small></h3>
<table><tr><th>LCN</th><th>이름</th><th class="n">MTBF</th><th class="n">MTTR</th><th>기여율</th><th></th></tr>{''.join(arows)}</table>
</div>
<div class="col">
<div class="card"><h3>부품<small>{SEL_ASSY} {sel["name"]} · MTBF h(부품 1개) · λ 10⁻⁶/h · 조립체 안 기여율 %</small></h3>
<table><tr><th>LCN</th><th>부품</th><th class="n">수량</th><th class="n">MTBF</th><th class="n">λ</th><th>기여율</th><th>할당 사유</th></tr>{''.join(prow)}</table></div>
<div class="card"><h3>정비 작업<small>{SEL_ASSY} {sel["name"]} · Task Code · 작업 시간 h · 연간 빈도</small></h3>{''.join(cards)}</div>
</div></div></div></div></body></html>"""
(Path(__file__).with_name("mockup-b.html")).write_text(html, encoding="utf-8")
print("ok")
