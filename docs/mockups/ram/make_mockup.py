"""RAM 화면 시안 A (장비 구성 · 정비 작업) HTML 생성. 값은 data/processed 실제 가상 데이터에서 읽는다."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data" / "processed"
SEL = "EQ-PRS"

eq = pd.read_csv(D / "equipment.csv")
lcn = pd.read_csv(D / "lcn.csv")
task = pd.read_csv(D / "task.csv")
fe = pd.read_csv(D / "failure_event.csv")
rep = pd.read_csv(D / "repair_event.csv").merge(fe[["failure_id", "equipment_id", "phase"]], on="failure_id")
NAMES = {"EQ-UNC": "언코일러", "EQ-LEV": "레벨러", "EQ-FED": "NC 롤 피더", "EQ-PRS": "기계식 프레스", "EQ-DIE": "프레스 금형"}


def n(v, d=0):
    s = f"{v:,.{d}f}".replace(",", " ")
    return s


tiles = []
for e in eq.itertuples():
    r = rep[rep.equipment_id == e.equipment_id]
    on = " on" if e.equipment_id == SEL else ""
    tiles.append(f"""<div class="tile{on}"><div class="tn">{NAMES[e.equipment_id]}<small>{e.lcn}</small></div>
      <div class="kv"><span>사전 MTBF</span><b>{n(e.prior_mtbf)}<i>h</i></b></div>
      <div class="kv"><span>예측 실수리 시간</span><b>{e.pred_mct_h:.2f}<i>h</i></b></div>
      <div class="kv"><span>고장 · 실측 평균</span><b>{len(r)}<i>건</i> {r.active_hours.mean():.2f}<i>h</i></b></div></div>""")

eq_code = eq.set_index("equipment_id").lcn[SEL]
L = lcn[lcn.lcn.str.startswith(eq_code)]
rows = []
for r in L.itertuples():
    lam = r.lambda_total * 1e6
    w = max(r.share * 100, 0.4)
    cls = {1: "l1", 2: "l2", 3: "l3"}[r.level]
    hi = " on" if r.lcn in ("PAB", "PAB01") else ""
    rows.append(f"""<tr class="{cls}{hi}"><td class="mono">{r.lcn}</td><td class="nm">{r.name}</td><td class="n">{r.qty}</td>
      <td class="n">{n(lam, 1)}</td><td><div class="bar"><i style="width:{w:.1f}%"></i></div></td><td class="n">{r.share*100:.1f}</td></tr>""")

T = task[task.equipment_id == SEL].copy()
act = rep[rep.equipment_id == SEL].groupby(["task_lcn", "task_code", "phase"]).active_hours.mean().unstack()
trs, dots = [], []
mx = 11
for i, t in enumerate(T.itertuples()):
    b = act.loc[(t.lcn, t.task_code), "before"] if (t.lcn, t.task_code) in act.index and "before" in act.columns else float("nan")
    a = act.loc[(t.lcn, t.task_code), "after"] if (t.lcn, t.task_code) in act.index and "after" in act.columns else float("nan")
    kind = "계획" if t.scheduled else "비계획"
    fb = "—" if pd.isna(b) else f"{b:.2f}"
    fa = "—" if pd.isna(a) else f"{a:.2f}"
    hi = " on" if (t.lcn, t.task_code) == ("PAB01", "HGOOAAA") else ""
    trs.append(f"""<tr class="{hi.strip()}"><td class="mono">{t.lcn}</td><td class="mono">{t.task_code}</td><td class="nm">{t.name}</td><td>{kind}</td>
      <td class="n">{t.annual_freq:.2f}</td><td class="n">{t.met_h:.2f}</td><td class="n">{fb}</td><td class="n">{fa}</td>
      <td><span class="tic"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></span></td></tr>""")
    if not t.scheduled:
        y = 30 + len(dots) * 44
        x = lambda v: 290 + v / mx * 500
        seg = [f'<text x="0" y="{y+4}" class="lb">{t.lcn} {t.name}</text>', f'<line x1="290" x2="790" y1="{y}" y2="{y}" class="grid"/>']
        if not pd.isna(b):
            seg.append(f'<rect x="{x(b)-5}" y="{y-5}" width="10" height="10" rx="2" class="pb"/>')
        if not pd.isna(a):
            seg.append(f'<rect x="{x(a)-5}" y="{y-5}" width="10" height="10" rx="2" class="pa"/>')
        seg.append(f'<path d="M{x(t.met_h)} {y-9} l7 9 -7 9 -7 -9z" class="pp"/>')
        dots.append("".join(seg))
ticks = "".join(f'<line x1="{290+v/mx*500}" x2="{290+v/mx*500}" y1="10" y2="{30+len(dots)*44-20}" class="tk"/><text x="{290+v/mx*500}" y="{30+len(dots)*44-4}" class="ax">{v}</text>' for v in range(0, 12, 2))

ICON = {
    "line": '<rect x="3" y="9" width="5" height="6" rx="1.5"/><rect x="16" y="9" width="5" height="6" rx="1.5"/><path d="M8 12h8"/>',
    "spc": '<path d="M3 17l5-6 4 3 6-8 3 4"/>',
    "ram": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 15v-3M12 15V9M16 15v-5"/>',
    "fmea": '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 10h16M10 10v9"/>',
    "data": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3 3 7 3s7-1.3 7-3V6"/>',
}
nav = "".join(f'<div class="ib{" on" if k == "ram" else ""}"><svg viewBox="0 0 24 24">{v}</svg></div>' for k, v in ICON.items())

html = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>RAM 시안 A</title><style>
:root{{--bg:#ECEFF2;--work:#D7DCE1;--rib:#E3E7EB;--chip:#CFD4DA;--tx:#16181C;--sub:#454B54;--mid:#9AA0A8;--sel:#323439;--line:rgba(0,0,0,.14)}}
*{{box-sizing:border-box;margin:0;padding:0}}html,body{{width:1920px;height:1080px;overflow:hidden}}
body{{background:var(--bg);color:var(--tx);font-family:"Segoe UI","Malgun Gothic",sans-serif;font-size:13px;font-variant-numeric:tabular-nums}}
.app{{display:grid;grid-template-columns:76px 1fr;grid-template-rows:56px 1fr;height:1080px}}
.top{{grid-column:1/3;background:var(--rib);display:flex;align-items:center;padding:0 20px;gap:16px;border-bottom:1px solid var(--line)}}
.top .t{{font-size:18px;font-weight:600}}.top .per{{color:var(--sub)}}.sp{{flex:1}}
.nav{{background:var(--rib);margin:12px 0;border-radius:0 14px 14px 0;padding:12px 14px;display:flex;flex-direction:column;gap:8px}}
.ib{{width:44px;height:44px;border-radius:8px;display:flex;align-items:center;justify-content:center;color:var(--sub)}}.ib.on{{background:var(--chip);color:var(--tx)}}
.ib svg{{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.ic{{width:32px;height:32px;border-radius:4px;display:inline-flex;align-items:center;justify-content:center;color:var(--sub);border:1px solid var(--line)}}
.ic svg{{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round}}
.tic{{width:24px;height:24px;border-radius:6px;display:flex;align-items:center;justify-content:center;border:1px solid var(--line);color:var(--sub)}}
.tic svg{{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.main{{padding:14px 18px;display:grid;grid-template-rows:118px 1fr;gap:12px;min-height:0}}
.tiles{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}
.tile{{background:var(--rib);border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;gap:3px;border:2px solid transparent}}
.tile.on{{border-color:var(--sel)}}.tn{{font-weight:600;font-size:14px;margin-bottom:3px}}.tn small{{font-weight:400;color:var(--sub);margin-left:8px;font-size:11.5px}}
.kv{{display:flex;justify-content:space-between;align-items:baseline}}.kv span{{color:var(--sub);font-size:12px}}.kv b{{font-size:17px;font-weight:600}}
.kv i{{font-style:normal;font-weight:400;color:var(--sub);font-size:11.5px;margin:0 6px 0 3px}}
.body{{display:grid;grid-template-columns:840px 1fr;gap:12px;min-height:0}}
.card{{background:var(--rib);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;min-height:0}}
.card h3{{font-size:13.5px;font-weight:600;margin-bottom:6px;display:flex;gap:10px;align-items:center}}.card h3 small{{font-weight:400;color:var(--sub);font-size:12px}}
.card h3 .r{{margin-left:auto;display:flex;gap:6px}}
table{{width:100%;border-collapse:collapse}}th{{color:var(--sub);font-weight:400;font-size:12px;text-align:left;padding:2px 8px 5px}}
td{{padding:0 8px;border-top:1px solid var(--line);height:26px;vertical-align:middle;white-space:nowrap}}
.n{{text-align:right}}th.n{{text-align:right}}.mono{{font-family:Consolas,"Segoe UI",monospace;font-size:12.5px}}
tr.l1 td{{font-weight:600;background:var(--chip)}}tr.l2 td{{font-weight:600}}tr.l2 .nm{{padding-left:22px}}tr.l3 .nm{{padding-left:40px;color:var(--sub)}}
tr.l3 td.mono{{color:var(--sub)}}tr.on td{{background:var(--work)}}tr.on td:first-child{{box-shadow:inset 3px 0 0 var(--sel)}}
.bar{{height:8px;border-radius:4px;background:var(--chip);width:180px}}.bar i{{display:block;height:8px;border-radius:4px;background:var(--sub)}}
.tt td{{height:34px}}.col{{display:grid;grid-template-rows:auto 1fr;gap:12px;min-height:0}}
.chips{{display:flex;gap:8px}}.chips span{{border:1px solid var(--line);border-radius:16px;padding:4px 13px;color:var(--sub);font-weight:400;font-size:12.5px}}
.chips span.on{{border:2px solid var(--sel);color:var(--tx);font-weight:600;padding:3px 12px}}
svg.f text.lb{{font-size:12.5px;fill:var(--tx)}}svg.f text.ax{{font-size:11px;fill:var(--sub);text-anchor:middle}}
.grid{{stroke:var(--line)}}.tk{{stroke:var(--line);stroke-dasharray:2 3}}.pb{{fill:#9AA0A8}}.pa{{fill:#16181C}}.pp{{fill:none;stroke:#16181C;stroke-width:1.5}}
.lg{{display:flex;gap:18px;color:var(--sub);font-size:12px;align-items:center}}.lg i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
</style></head><body><div class="app">
<div class="top"><span class="t">RAM · 장비 구성 · 정비 작업</span><span class="per">프레스 라인 · 2020.05.04.~2021.05.04. · 연간 8 760시간</span><span class="sp"></span>
<div class="chips"><span class="on">형식지화 전·후</span><span>전체</span></div>
<span class="ic"><svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/></svg></span></div>
<div class="nav">{nav}</div>
<div class="main"><div class="tiles">{''.join(tiles)}</div>
<div class="body">
<div class="card"><h3>LCN 구성표<small>기계식 프레스 · 부품 {int((L.level==3).sum())}종 · λ 10⁻⁶/h · 직렬 합</small>
<span class="r"><span class="ic"><svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg></span></span></h3>
<table><tr><th>LCN</th><th>이름</th><th class="n">수량</th><th class="n">λ</th><th>기여율</th><th class="n">%</th></tr>{''.join(rows)}</table></div>
<div class="col">
<div class="card"><h3>정비 작업<small>LCN + Task Code · 연간 빈도 · 시간 h</small></h3>
<table class="tt"><tr><th>LCN</th><th>Task Code</th><th>작업</th><th>구분</th><th class="n">연간 빈도</th><th class="n">예측</th><th class="n">실측 전</th><th class="n">실측 후</th><th></th></tr>{''.join(trs)}</table></div>
<div class="card"><h3>예측 작업 시간 · 실측 실수리 시간<small>비계획 작업 · h</small>
<span class="r lg"><span><svg width="14" height="14"><path d="M7 1l5 6-5 6-5-6z" fill="none" stroke="#16181C" stroke-width="1.4"/></svg> 예측</span><span><i style="background:#9AA0A8"></i>실측 전</span><span><i style="background:#16181C"></i>실측 후</span></span></h3>
<svg class="f" viewBox="0 0 800 {30+len(dots)*44}" width="100%">{ticks}{''.join(dots)}</svg></div>
</div></div></div></div></body></html>"""
(Path(__file__).with_name("mockup-a.html")).write_text(html, encoding="utf-8")
print("ok")
