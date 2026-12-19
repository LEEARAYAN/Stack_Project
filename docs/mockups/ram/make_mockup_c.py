"""RAM 화면 시안 C (신뢰도 할당 근거 보기) HTML 생성. 값은 설정과 core 계산에서 읽는다.

사용자 의견(2026.12.18.) 반영
- 시안 B는 PSA(정비 지원) 쪽에 가깝다. 신뢰도 분석은 하부 부품마다 할당한 고장률과 그 근거가 핵심이다.
- 부품마다 출처(NPRD·EPRD·NSWC-11), Category·Subcategory, 자료 환경(GB·GF·GM)과 사용 환경, 환경 변환 계수,
  NSWC-11이면 식과 입력값, 현실성 점검(나사 MTBF 10 h 같은 값 걸러 내기)을 보인다.
- CA(치명도 분석)는 장비 고유의 우선순위다. 발생 사건의 AP와 따로 표시한다.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from core import data, lcn as lc  # noqa: E402

D = ROOT / "data" / "processed"
SEL_EQ, SEL_ASSY, SEL_NPRD, SEL_NSWC = "EQ-PRS", "PAA", "PAA02", "PAA04"
NAMES = {"EQ-UNC": "언코일러", "EQ-LEV": "레벨러", "EQ-FED": "NC 롤 피더", "EQ-PRS": "기계식 프레스", "EQ-DIE": "프레스 금형"}

cfg = data.config("press_line_lcn")
T = lc.rollup(lc.build_table(cfg), cfg["spm"])
code = cfg["equipment"][SEL_EQ]
E = T[T.lcn.str.startswith(code)]
A = E[E.level == 2]
sel = E[E.lcn == SEL_ASSY].iloc[0]
P = E[E.lcn.str.startswith(SEL_ASSY) & (E.level == 3)]
leaf = T[T.method != ""]

# CA 순위: 가장 높은 심각도 범주(I이 가장 높음) → 그 범주 Cr 합 순
fm = pd.read_csv(D / "fmeca_mode.csv")
order = {"I": 1, "II": 2, "III": 3, "IV": 4}
fm["o"] = fm.severity_cat.map(order)
top = fm.sort_values("o").groupby("equipment_id").first().o
cr = fm[fm.o == fm.equipment_id.map(top)].groupby("equipment_id").cm_8760h.sum()
rank = sorted(top.index, key=lambda e: (top[e], -cr[e]))
ca_rank = rank.index(SEL_EQ) + 1
ca_cat = {v: k for k, v in order.items()}[top[SEL_EQ]]


def sp(v, d=0):
    return f"{v:,.{d}f}".replace(",", " ")


def chk(s):
    if s == "정상":
        return '<span class="ok">정상</span>'
    if s.startswith("마모"):
        return '<span class="wr">마모 부품</span>'
    return '<span class="ng">검토 필요</span>'


chips = "".join(f'<span class="{"on" if e == SEL_EQ else ""}">{NAMES[e]}</span>' for e in cfg["equipment"])

# 조립체 선택 목록(펼친 상태): 장비 → 조립체 → 하부 조립체. 정비 대상·분석 범위·MTBF·검토 수
def scope(r):
    return {(True, True): "RAM·정비", (True, False): "RAM", (False, True): "정비", (False, False): "—"}[(bool(r.ram), bool(r.maint))]


asm = E[E.lcn.isin(set(E.assy)) & (E.level >= 2)]
trows = []
for r in asm.itertuples():
    sub = E[E.lcn.str.startswith(r.lcn) & ~E.lcn.isin(set(E.assy))]
    bad = sub.check.str.startswith("검토").sum()
    mixs = " · ".join(f"{k} {v}" for k, v in sub.apply(scope, axis=1).value_counts().items())
    has_child = any(E.assy == r.lcn) and any(asm.assy == r.lcn)
    on = "on" if r.lcn == SEL_ASSY else ""
    ind = (r.level - 2) * 22
    car = '<i class="car">▾</i>' if has_child else '<i class="car"></i>'
    trows.append(f"""<tr class="{on}"><td class="mono"><span style="padding-left:{ind}px">{car}{r.lcn}</span></td><td class="nm">{r.name}</td>
      <td><span class="sc">{scope(r)}</span></td><td class="sm">{mixs}</td><td class="n">{"예" if r.maint else "—"}</td>
      <td class="n">{sp(r.assy_mtbf_h)}</td><td class="n">{len(sub)}</td><td class="n">{bad or "—"}</td></tr>""")
drop = f"""<div class="drop"><div class="dh"><span class="mono">{code}</span> {NAMES[SEL_EQ]} · 조립체 {len(asm)}</div>
<table><tr><th>LCN</th><th>이름</th><th>분석 범위</th><th>하위 부품 범위</th><th class="n">정비 대상</th><th class="n">MTBF h</th><th class="n">부품</th><th class="n">검토</th></tr>{''.join(trows)}</table></div>"""

# 부품 표
prow = []
for r in P.itertuples():
    on = "on" if r.lcn in (SEL_NPRD, SEL_NSWC) else ""
    if r.method == "NSWC-11":
        item, env, src = f"식 {r.nswc['eq']} · 베어링", "—", "계산"
    else:
        item = f'<b>{r.category}</b> › {r.subcategory or "—"}'
        env = f"{r.data_env} → {r.env}" + (f' <span class="cf">÷ {r.env_factor:g}</span>' if r.env_factor != 1 else "")
        src = f"{r.lam0:g} /10⁶ {'h' if r.unit == 'h' else '회'}"
    prow.append(f"""<tr class="{on}"><td class="mono lc">{r.lcn}</td><td class="nm">{r.name}<small>{r.part_no}</small></td>
      <td class="n">{r.qty}</td><td><span class="sc">{scope(r)}</span></td><td><span class="md">{r.method}</span></td><td class="it">{item}</td>
      <td class="mono">{env}</td><td class="n">{src}</td><td class="n">{r.lambda_h * 1e6:.2f}</td>
      <td class="n big">{sp(r.part_mtbf_h)}</td><td>{chk(r.check)}</td></tr>""")

# NPRD 조회 근거(선택 부품)
n = T.set_index("lcn").loc[SEL_NPRD]
parts = n.ref.split(",")
crumbs = " › ".join(f"<span>{x}</span>" for x in parts)
nprd_rows = [
    ("자료집", f"{n.method}-2023 · Part Summaries"),
    ("항목", f'<div class="crumb">{crumbs}</div>'),
    ("Category · Subcategory", f"{n.category} · {n.subcategory or '—'}"),
    ("품질", f"{n.data_quality} → {n.quality} · 계수 {n.quality_factor:g}"),
    ("자료 환경 → 사용 환경", f"{n.data_env} → {n.env} · MTBF × {n.env_factor:g} (MIL-HDBK-338B 표 10.3-3)"),
    ("자료값", f"{n.lam0:g} /10⁶ h"),
    ("환산", f"{n.lam0:g} ÷ {n.env_factor:g} = <b>{n.lambda_h * 1e6:.2f}</b> /10⁶ h"),
    ("부품 MTBF", f"<b>{sp(n.part_mtbf_h)}</b> h"),
    ("대리 항목", n.proxy or "—"),
]
nprd_html = "".join(f'<div class="kv"><span class="k">{k}</span><div>{v}</div></div>' for k, v in nprd_rows)

# NSWC-11 계산 근거(선택 부품)
b = T.set_index("lcn").loc[SEL_NSWC]
lam, steps = lc.nswc_lambda(b.nswc)
REF = {"λBE,B": "식 7-2 · L10 = 10⁶/(60n) × (LS/LA)^y", "CR": "표 7-2", "Cν": "식 7-6", "CCW": "식 7-7",
       "Ct": "그림 7.5", "CSF": "표 7-3", "CC": "표 7-4"}
srows = "".join(f'<tr><td class="mono sy">{s}</td><td>{i}</td><td class="n big">{v:.3g}</td><td class="sm">{REF[s]}</td></tr>'
                for s, i, v in steps)

# 점검 요약(장비 전체)
E_leaf = leaf[leaf.lcn.str.startswith(code)]
n_ok, n_wear = (E_leaf.check == "정상").sum(), E_leaf.check.str.startswith("마모").sum()
all_bad = leaf[leaf.check.str.startswith("검토")]

ICON = {
    "line": '<rect x="3" y="9" width="5" height="6" rx="1.5"/><rect x="16" y="9" width="5" height="6" rx="1.5"/><path d="M8 12h8"/>',
    "spc": '<path d="M3 17l5-6 4 3 6-8 3 4"/>',
    "ram": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 15v-3M12 15V9M16 15v-5"/>',
    "fmea": '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 10h16M10 10v9"/>',
    "data": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3 3 7 3s7-1.3 7-3V6"/>',
}
nav = "".join(f'<div class="ib{" on" if k == "ram" else ""}"><svg viewBox="0 0 24 24">{v}</svg></div>' for k, v in ICON.items())
tabs = '<div class="tabs"><span class="on">신뢰도</span><span>정비·지원</span></div>'
badl = "".join(f'<div class="bd"><span class="mono">{r.lcn}</span> {r.name} · {sp(r.part_mtbf_h)} h</div>' for r in all_bad.itertuples()) or "—"

html = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>RAM 시안 C</title><style>
:root{{--bg:#ECEFF2;--work:#D7DCE1;--rib:#E3E7EB;--chip:#CFD4DA;--tx:#16181C;--sub:#454B54;--mid:#9AA0A8;--sel:#323439;--line:rgba(0,0,0,.14)}}
*{{box-sizing:border-box;margin:0;padding:0}}html,body{{width:1920px;height:1080px;overflow:hidden}}
body{{background:var(--bg);color:var(--tx);font-family:"Segoe UI","Malgun Gothic",sans-serif;font-size:13px;font-variant-numeric:tabular-nums}}
.app{{display:grid;grid-template-columns:76px 1fr;grid-template-rows:56px 1fr;height:1080px}}
.top{{grid-column:1/3;background:var(--rib);display:flex;align-items:center;padding:0 20px;gap:16px;border-bottom:1px solid var(--line)}}
.top .t{{font-size:18px;font-weight:600}}.top .per{{color:var(--sub)}}.spc{{flex:1}}
.tabs{{display:flex;gap:4px;background:var(--chip);border-radius:8px;padding:3px}}.tabs span{{padding:4px 14px;border-radius:6px;color:var(--sub)}}.tabs span.on{{background:var(--rib);color:var(--tx);font-weight:600}}
.nav{{background:var(--rib);margin:12px 0;border-radius:0 14px 14px 0;padding:12px 14px;display:flex;flex-direction:column;gap:8px}}
.ib{{width:44px;height:44px;border-radius:8px;display:flex;align-items:center;justify-content:center;color:var(--sub)}}.ib.on{{background:var(--chip);color:var(--tx)}}
.ib svg{{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.ic{{width:32px;height:32px;border-radius:4px;display:inline-flex;align-items:center;justify-content:center;color:var(--sub);border:1px solid var(--line)}}
.ic svg{{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round}}
.tic{{width:24px;height:24px;border-radius:6px;display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);color:var(--sub)}}
.tic svg{{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}}
.chips{{display:flex;gap:8px}}.chips span{{border:1px solid var(--line);border-radius:16px;padding:4px 13px;color:var(--sub);font-size:12.5px}}
.chips span.on{{border:2px solid var(--sel);color:var(--tx);font-weight:600;padding:3px 12px}}
.main{{padding:14px 18px;display:grid;grid-template-rows:104px 1fr;gap:12px;min-height:0}}
.head{{display:grid;grid-template-columns:1fr 210px 230px 230px 300px;gap:12px}}
.tile{{background:var(--rib);border-radius:10px;padding:11px 16px;display:flex;flex-direction:column;gap:4px}}
.tile .l{{color:var(--sub);font-size:12px}}.tile .v{{font-size:28px;font-weight:600;line-height:1.1}}.tile .v i{{font-style:normal;font-size:14px;font-weight:400;color:var(--sub);margin-left:4px}}
.tile .s{{color:var(--sub);font-size:11.5px}}.tile.d .nmh{{font-size:18px;font-weight:600}}.tile.d .nmh .mono{{font-size:15px;color:var(--sub);margin-right:10px}}
.tile.d .ds{{font-size:13.5px;line-height:1.5}}.tile.ca{{border:2px solid var(--sel)}}
.bd{{font-size:12px}}
.body{{display:grid;grid-template-columns:1fr;gap:12px;min-height:0}}.main{{position:relative}}
.card{{background:var(--rib);border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;min-height:0}}
.card h3{{font-size:13.5px;font-weight:600;margin-bottom:6px;display:flex;gap:10px;align-items:center}}.card h3 small{{font-weight:400;color:var(--sub);font-size:12px}}
.col{{display:grid;grid-template-rows:auto 1fr;gap:12px;min-height:0}}.pair{{display:grid;grid-template-columns:1fr 1.25fr;gap:12px;min-height:0}}
table{{width:100%;border-collapse:collapse}}th{{color:var(--sub);font-weight:400;font-size:12px;text-align:left;padding:2px 8px 5px;white-space:nowrap}}
td{{padding:0 8px;border-top:1px solid var(--line);height:44px;vertical-align:middle}}th.n,.n{{text-align:right;white-space:nowrap}}
.mono{{font-family:Consolas,"Segoe UI",monospace;font-size:12.5px}}.lc{{width:96px}}
tr.on td{{background:var(--work)}}tr.on td:first-child{{box-shadow:inset 3px 0 0 var(--sel)}}
.nm{{font-weight:600;white-space:nowrap}}.nm small{{display:block;font-weight:400;color:var(--sub);font-size:11px}}.big{{font-size:15px;font-weight:600}}
.sm{{color:var(--sub);font-size:12px;white-space:nowrap}}.it{{font-size:12.5px}}.it b{{font-weight:600}}
.md{{border:1px solid var(--line);border-radius:4px;padding:1px 7px;font-size:12px}}.cf{{background:var(--chip);border-radius:4px;padding:1px 6px}}
.ok{{color:var(--sub)}}.wr{{border:1px solid var(--sub);border-radius:4px;padding:1px 7px;font-size:12px}}.ng{{background:var(--sel);color:#F2F3F5;border-radius:4px;padding:2px 8px;font-size:12px;font-weight:600}}
.kv{{display:grid;grid-template-columns:150px 1fr;gap:10px;padding:7px 2px;border-top:1px solid var(--line);line-height:1.45}}.kv .k{{color:var(--sub);font-size:12px}}
.crumb span{{background:var(--work);border-radius:4px;padding:1px 7px;font-family:Consolas,monospace;font-size:12.5px}}
.sy{{width:70px;font-size:14px}}.eq{{margin-top:8px;padding:8px 10px;background:var(--work);border-radius:8px;font-size:13.5px}}.eq b{{font-size:16px}}
.pick{{border:2px solid var(--sel)}}.cv{{margin-left:12px;display:inline-flex;width:26px;height:26px;border-radius:6px;background:var(--chip);align-items:center;justify-content:center;vertical-align:middle}}
.cv svg{{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}
.drop{{position:absolute;left:18px;top:122px;width:1000px;background:var(--rib);border-radius:12px;padding:10px 14px 12px;box-shadow:0 10px 30px rgba(0,0,0,.25);border:1px solid var(--line)}}
.drop .dh{{color:var(--sub);font-size:12.5px;margin-bottom:6px}}.drop td{{height:40px}}.car{{display:inline-block;width:16px;font-style:normal;color:var(--sub)}}
.sc{{border:1px solid var(--line);border-radius:10px;padding:1px 9px;font-size:12px;white-space:nowrap}}
</style></head><body><div class="app">
<div class="top"><span class="t">RAM · 신뢰도 할당</span>{tabs}<div class="chips">{chips}</div><span class="spc"></span>
<span class="per">사용 환경 {cfg["env"]} · 품질 {cfg["quality"]} · SPM {cfg["spm"]}</span>
<span class="ic"><svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/></svg></span></div>
<div class="nav">{nav}</div>
<div class="main">
<div class="head">
 <div class="tile d pick"><div class="nmh"><span class="mono">{SEL_ASSY}</span>{sel["name"]}<span class="cv"><svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg></span></div><div class="ds">{sel["desc"]}</div>
   <div class="s">상위 {NAMES[SEL_EQ]} · 부품 {len(P)}종 · 장비 고장률의 {sel["share"] * 100:.1f} %</div></div>
 <div class="tile"><span class="l">조립체 MTBF</span><span class="v">{sp(sel["assy_mtbf_h"])}<i>h</i></span></div>
 <div class="tile"><span class="l">부품 점검 · {NAMES[SEL_EQ]}</span><span class="v">{n_ok}<i>정상</i> {n_wear}<i>마모</i></span><span class="s">부품 {len(E_leaf)}종</span></div>
 <div class="tile ca"><span class="l">CA 순위 · 장비 고유</span><span class="v">{ca_rank}<i>/ {len(rank)}</i></span><span class="s">최고 심각도 범주 {ca_cat} · Cr {cr[SEL_EQ]:.2f}</span></div>
 <div class="tile"><span class="l">검토 필요 · 라인 전체</span>{badl}</div>
</div>
<div class="body">
<div class="col">
<div class="card"><h3>부품 고장률 할당<small>{SEL_ASSY} {sel["name"]} · λ 10⁻⁶/h · MTBF h(부품 1개)</small></h3>
<table><tr><th>LCN</th><th>부품</th><th class="n">수량</th><th>분석 범위</th><th>출처</th><th>Category › Subcategory</th><th>환경</th><th class="n">자료값</th><th class="n">λ</th><th class="n">MTBF</th><th>점검</th></tr>{''.join(prow)}</table></div>
<div class="pair">
<div class="card"><h3>자료집 조회<small><span class="mono">{SEL_NPRD}</span> {n["name"]}</small></h3>{nprd_html}</div>
<div class="card"><h3>NSWC-11 계산<small><span class="mono">{SEL_NSWC}</span> {b["name"]} · 7장 식 {b.nswc["eq"]} · 구름 베어링</small></h3>
<table><tr><th>기호</th><th>입력</th><th class="n">값</th><th>근거</th></tr>{srows}</table>
<div class="eq">λBE = λBE,B × CR × Cν × CCW × Ct × CSF × CC = <b>{lam:.2f}</b> /10⁶ h · MTBF <b>{sp(1e6 / lam)}</b> h</div></div>
</div></div></div>{drop}</div></div></body></html>"""
(Path(__file__).with_name("mockup-c.html")).write_text(html, encoding="utf-8")
(Path(__file__).with_name("mockup-c-closed.html")).write_text(html.replace(drop, ""), encoding="utf-8")
print("ok")
