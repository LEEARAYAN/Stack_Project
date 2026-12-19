"""장비 구성표(LCN)로 부품 고장률·MTBF와 그 근거를 계산 (설계서 4.2절).

LCN 번호 (설계서 4.2.1)
- 장비 1글자 + 조립체 2글자(AA~ZZ, I·O 제외) + 부품 2자리(00~99, 넘으면 A1~A9, B1…, I·O 제외)
- 레벨 = 1 + (길이 - 1) / 2, 상위 조립 = 끝 2자리를 뗀 LCN

부품 고장률 출처(method)
- NPRD·EPRD: 자료집 값 lam0(/10⁶ h 또는 /10⁶ 회)을 조회한다. 자료 환경(data_env)이 사용 환경(env)과 다르면
  MIL-HDBK-338B 표 10.3-3 환경 변환 계수를, 자료 품질이 다르면 표 10.3-2 품질 계수를 곱한다.
  두 표는 MTBF에 곱하는 계수이므로 고장률은 계수로 나눈다.
- NSWC-11: 핸드북 식에 입력값을 넣어 계산한다. 지금은 베어링(7장 식 7-4)과 고정값(본문 추정값)을 지원한다.
- 출처는 부품마다 하나만 쓴다(2026.12.18. 사용자 지시). 자료집 값을 쓰면 NSWC-11 계수를 곱하지 않고,
  NSWC-11로 계산하면 자료집 값을 쓰지 않는다. 임의 보정 계수(factor)는 두지 않는다.
- 부품 고장률(시간당) λᵢ = 출처 고장률 × 가동률(duty) / 10⁶. 횟수형은 × SPM × 60

분석 범위 (GEIA-STD-0007-B, 방위사업청 체계지원분석 업무 매뉴얼 기준. 0007-C 원문은 확인 필요)
- ram: RAM 정보를 기록하는 품목(XB의 RAM Indicator. "Y"인 품목만 B·C 엔터티를 작성). maint: 정비 분석 대상(체계지원분석 대상 품목).
  값을 적지 않으면 상위 조립체 값을 물려받는다. 정비 작업은 maint 품목에만 만들 수 있다.
- 장비 고장률 = Σ(누적 수량 × λᵢ), 직렬 가정. MTTR은 정비 작업(Task Code) 단위로 따로 다룬다.

현실성 점검(check): 부품 1개 MTBF가 1년(8 760 h)보다 짧은데 마모 부품 사유(wear)가 없거나,
구조·체결 부품이 10만 h보다 짧으면 "검토 필요"로 표시한다.
"""
from __future__ import annotations

import math
import re
from typing import Mapping

import pandas as pd

COLUMNS = ["lcn", "level", "assy", "name", "ref", "category", "subcategory", "part_no", "maker", "qty",
           "method", "lam0", "unit", "data_env", "env", "data_quality", "quality", "duty", "ram", "maint",
           "nswc", "proxy", "wear", "mode", "desc", "note"]

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"           # I·O 제외(1·0과 헷갈림)
_ASSY = re.compile(f"^[{LETTERS}]{{2}}$")
_PART = re.compile(f"^([0-9]{{2}}|[{LETTERS}][1-9])$")

# MIL-HDBK-338B 표 10.3-3 (직렬 MTBF에 곱함). 행 = 자료 환경, 열 = 사용 환경. 지상·해상 일부만 옮김
ENV_MTBF = {
    "GB": {"GB": 1.0, "GF": 0.5, "GM": 0.2, "NS": 0.3, "NU": 0.1},
    "GF": {"GB": 1.9, "GF": 1.0, "GM": 0.4, "NS": 0.6, "NU": 0.3},
    "GM": {"GB": 4.6, "GF": 2.5, "GM": 1.0, "NS": 1.4, "NU": 0.7},
    "NS": {"GB": 3.3, "GF": 1.8, "GM": 0.7, "NS": 1.0, "NU": 0.5},
    "NU": {"GB": 7.2, "GF": 3.9, "GM": 1.6, "NS": 2.2, "NU": 1.0},
}
# MIL-HDBK-338B 표 10.3-2 (직렬 MTBF에 곱함). Military = Full Military
QUALITY_MTBF = {
    "Military": {"Military": 1.0, "Commercial": 0.3},
    "Commercial": {"Military": 3.3, "Commercial": 1.0},
}
METHODS = ("NPRD", "EPRD", "NSWC-11")

# NSWC-11 7장 베어링 계수표
_CSF = {  # 표 7-3 (볼, 롤러)
    "uniform": (1.0, 1.0), "light": (1.5, 1.0), "moderate": (2.0, 1.3), "heavy": (2.5, 1.7), "extreme": (3.0, 2.0)}
_CC = {   # 표 7-4 (지름 100 mm 미만, 초과)
    "extreme_clean": (1.0, 1.0), "high_clean": (1.4, 1.2), "normal": (1.8, 1.4), "slight": (2.5, 2.0), "severe": (5.0, 3.3)}
_KO = {"uniform": "균일 하중", "light": "가벼운 충격", "moderate": "중간 충격", "heavy": "큰 충격", "extreme": "극심한 충격",
       "extreme_clean": "극청정", "high_clean": "고청정(10 µm 필터)", "normal": "보통", "slight": "약간 오염", "severe": "심한 오염"}
STRUCTURAL = ("Fasteners and Hardware", "Bracket", "Cover", "Connecting Rod", "Flywheel")
YEAR_H = 8760


def level(lcn: str) -> int:
    return 1 + (len(lcn) - 1) // 2


def parent(lcn: str) -> str:
    return lcn[:-2] if len(lcn) > 1 else ""


def check_lcn(lcn: str) -> None:
    if len(lcn) < 1 or (len(lcn) - 1) % 2 or not lcn[0].isalpha() or not lcn[0].isupper():
        raise ValueError(f"LCN 형식 오류(장비 1글자 + 2자리씩): {lcn}")
    segs = [lcn[i:i + 2] for i in range(1, len(lcn), 2)]
    if segs and not _ASSY.match(segs[0]):
        raise ValueError(f"조립체 번호는 AA~ZZ(I·O 제외): {lcn}")
    for s in segs[1:]:
        if not _PART.match(s):
            raise ValueError(f"부품 번호는 00~99, 다음 A1~Z9(I·O 제외): {lcn}")


def build_table(cfg: Mapping) -> pd.DataFrame:
    """설정(press_line_lcn.yaml)을 표로 펼치고 검사한다."""
    rows, flags = [], {}
    for p in cfg["parts"]:
        _check_source(p)
        ref = p.get("ref", "")
        cat, _, sub = ref.partition(",") if p.get("method") != "NSWC-11" else ("", "", "")
        up = flags.get(parent(p["lcn"]), (True, True))
        flags[p["lcn"]] = (bool(p.get("ram", up[0])), bool(p.get("maint", up[1])))
        rows.append({
            "lcn": p["lcn"], "level": level(p["lcn"]), "assy": parent(p["lcn"]),
            "name": p["name"], "ref": ref, "category": cat.strip(), "subcategory": sub.strip(),
            "part_no": p.get("part_no", ""), "maker": p.get("maker", ""), "qty": int(p.get("qty", 1)),
            "method": p.get("method", ""), "lam0": p.get("lam0"), "unit": p.get("unit", ""),
            "env": p.get("env", cfg.get("env", "")), "data_env": p.get("data_env", p.get("env", cfg.get("env", ""))),
            "quality": p.get("quality", cfg.get("quality", "")),
            "data_quality": p.get("data_quality", p.get("quality", cfg.get("quality", ""))),
            "duty": float(p.get("duty", 1.0)), "ram": flags[p["lcn"]][0], "maint": flags[p["lcn"]][1], "nswc": p.get("nswc"),
            "proxy": p.get("proxy", ""), "wear": p.get("wear", ""), "mode": p.get("mode", ""),
            "desc": p.get("desc", ""), "note": p.get("note", ""),
        })
    df = pd.DataFrame(rows, columns=COLUMNS)
    validate(df)
    return df


def _check_source(p: Mapping) -> None:
    """출처는 하나만: 자료집(NPRD·EPRD) 값이면 NSWC 입력이 없고, NSWC-11이면 자료집 값이 없다."""
    if "factor" in p:
        raise ValueError(f"{p['lcn']}: 보정 계수(factor)는 쓰지 않는다. 자료집 값을 그대로 쓰거나 NSWC-11로 계산한다")
    m = p.get("method")
    if m in ("NPRD", "EPRD") and "nswc" in p:
        raise ValueError(f"{p['lcn']}: 자료집 값을 쓰는 부품에 NSWC-11 입력을 함께 넣지 않는다")
    if m == "NSWC-11" and any(k in p for k in ("lam0", "unit", "data_env", "data_quality")):
        raise ValueError(f"{p['lcn']}: NSWC-11로 계산하는 부품에 자료집 값·환경을 함께 넣지 않는다")


def validate(df: pd.DataFrame) -> None:
    if not df.lcn.is_unique:
        raise ValueError(f"LCN 중복: {df.lcn[df.lcn.duplicated()].tolist()}")
    for x in df.lcn:
        check_lcn(x)
    known = set(df.lcn)
    orphan = [x for x in df.assy if x and x not in known]
    if orphan:
        raise ValueError(f"상위 조립이 없는 LCN: {orphan}")
    leaf = ~df.lcn.isin(set(df.assy))
    if (~leaf & (df.lam0.notna() | df.nswc.notna())).any():
        raise ValueError("조립 행에는 고장률을 넣지 않는다(하위 합으로 계산)")
    for r in df[leaf].itertuples():
        if r.method not in METHODS:
            raise ValueError(f"{r.lcn}: 출처(method)는 {METHODS} 중 하나")
        if r.method == "NSWC-11":
            if not isinstance(r.nswc, Mapping) or r.nswc.get("model") not in ("bearing", "fixed"):
                raise ValueError(f"{r.lcn}: NSWC-11 입력(nswc.model = bearing | fixed)이 없다")
            nswc_lambda(r.nswc)   # 입력 범위 검사
            continue
        if pd.isna(r.lam0) or r.unit not in ("h", "c"):
            raise ValueError(f"{r.lcn}: 자료집 값(lam0)과 단위(h | c)가 필요하다")
        if not r.category:
            raise ValueError(f"{r.lcn}: 자료집 항목명(ref)에 Category가 없다")
        if r.data_env not in ENV_MTBF or r.env not in ENV_MTBF[r.data_env]:
            raise ValueError(f"{r.lcn}: 환경 {r.data_env} → {r.env} 변환 계수가 없다")
        if r.data_quality not in QUALITY_MTBF or r.quality not in QUALITY_MTBF[r.data_quality]:
            raise ValueError(f"{r.lcn}: 품질 {r.data_quality} → {r.quality} 변환 계수가 없다")


def nswc_lambda(n: Mapping) -> tuple[float, list[tuple[str, str, float]]]:
    """NSWC-11 식으로 고장률(/10⁶ h)과 (기호, 입력, 계수) 목록을 낸다."""
    if n["model"] == "fixed":
        return float(n["value"]), [("λ", "핸드북 값 그대로", float(n["value"]))]
    kind = n["kind"]
    if kind not in ("ball", "roller"):
        raise ValueError("베어링 종류는 ball | roller")
    ratio, rpm, r = float(n["load_ratio"]), float(n["n_rpm"]), float(n["reliability_pct"])
    if not (0 < ratio <= 1.4) or rpm <= 0 or not (0 < r < 100):
        raise ValueError("하중비 LA/LS 0~1.4, 회전 속도 > 0, 신뢰도 0~100 %")
    if n["service"] not in _CSF or n["contamination"] not in _CC:
        raise ValueError(f"사용 조건 {list(_CSF)}, 오염도 {list(_CC)}")
    y = 3.0 if kind == "ball" else 3.3
    l10 = 1e6 / (60 * rpm) * (1 / ratio) ** y                       # 식 7-2
    base = 1e6 / l10
    cr = 0.223 / math.log(100 / r) ** (2 / 3)                        # 표 7-2
    cv = float(n.get("visc_ratio", 1.0)) ** 0.54                     # 식 7-6
    w = float(n.get("water_pct", 0))
    ccw = 1.0 + 25.50 * w - 16.25 * w ** 2                           # 식 7-7
    t = float(n.get("temp_c", 25))
    ct = 1.0 if t < 183 else (t / 183) ** 3                          # 그림 7.5
    csf = _CSF[n["service"]][0 if kind == "ball" else 1]             # 표 7-3
    cc = _CC[n["contamination"]][0 if float(n["dia_mm"]) < 100 else 1]  # 표 7-4
    steps = [("λBE,B", f"1/L10 = 1/{_n(l10)} h (n {rpm:g} rpm, LA/LS {ratio:g}, y {y:g})", base),
             ("CR", f"신뢰도 {r:g} %", cr), ("Cν", f"점도비 {n.get('visc_ratio', 1.0):g}", cv),
             ("CCW", f"수분 {w:g} %", ccw), ("Ct", f"{t:g} ℃", ct),
             ("CSF", _KO[n["service"]], csf), ("CC", f"{_KO[n['contamination']]}, 지름 {float(n['dia_mm']):g} mm", cc)]
    return base * cr * cv * ccw * ct * csf * cc, steps


def rollup(df: pd.DataFrame, spm: float) -> pd.DataFrame:
    """부품 시간당 고장률, 누적 수량, 기여 고장률, 조립 고장률, 근거, 현실성 점검을 붙인다."""
    out = df.copy()
    qty = dict(zip(out.lcn, out.qty))
    out["cum_qty"] = [_cum_qty(x, qty) for x in out.lcn]
    src, envf, qf, nswc_txt = [], [], [], []
    for r in out.itertuples():
        if r.method == "NSWC-11":
            lam, steps = nswc_lambda(r.nswc)
            src.append(lam); envf.append(1.0); qf.append(1.0)
            nswc_txt.append(" × ".join(f"{s} {v:.3g} ({i})" for s, i, v in steps))
        elif pd.notna(r.lam0):
            conv = 1.0 if r.unit == "h" else spm * 60
            src.append(r.lam0 * conv)
            envf.append(ENV_MTBF[r.data_env][r.env]); qf.append(QUALITY_MTBF[r.data_quality][r.quality])
            nswc_txt.append("")
        else:
            src.append(0.0); envf.append(1.0); qf.append(1.0); nswc_txt.append("")
    out["lam_src"] = src                 # 자료집 값(시간 환산) 또는 NSWC-11 계산값, /10⁶ h
    out["env_factor"] = envf             # MTBF 계수(338B 표 10.3-3)
    out["quality_factor"] = qf           # MTBF 계수(338B 표 10.3-2)
    out["nswc_calc"] = nswc_txt
    out["lambda_h"] = out.lam_src / out.env_factor / out.quality_factor * out.duty / 1e6
    out["lambda_contrib"] = out.cum_qty * out.lambda_h
    leaf_contrib = dict(zip(out.lcn, out.lambda_contrib))
    out["lambda_total"] = [sum(v for k, v in leaf_contrib.items() if k.startswith(x)) for x in out.lcn]
    root = out.lcn.str[0].map(dict(zip(out[out.level == 1].lcn, out[out.level == 1].lambda_total)))
    out["share"] = out.lambda_total / root
    out["part_mtbf_h"] = [1 / x if x > 0 else float("nan") for x in out.lambda_h]
    out["assy_mtbf_h"] = [1 / x if x > 0 else float("nan") for x in out.lambda_total]
    leaf = out.method != ""
    out["basis"] = [_basis(r, spm) if l else "" for r, l in zip(out.itertuples(), leaf)]
    out["check"] = [_check(r) if l else "" for r, l in zip(out.itertuples(), leaf)]
    return out


def _basis(r, spm: float) -> str:
    if r.method == "NSWC-11":
        s = f"NSWC-11 {r.nswc.get('eq', '')}: {r.nswc_calc}"
    else:
        unit = "/10⁶ h" if r.unit == "h" else f"/10⁶ 회 × SPM {spm:g} × 60"
        s = f"{r.method} '{r.ref}' {r.data_quality} {r.data_env} {r.lam0:g} {unit}"
        if r.env_factor != 1:
            s += f" ÷ 환경 {r.data_env}→{r.env} {r.env_factor:g}(338B 표 10.3-3)"
        if r.quality_factor != 1:
            s += f" ÷ 품질 {r.data_quality}→{r.quality} {r.quality_factor:g}(338B 표 10.3-2)"
    if r.duty != 1:
        s += f" × 가동률 {r.duty:g}"
    s += f" = {r.lambda_h * 1e6:.3g} /10⁶ h"
    extra = [x for x in (r.proxy and f"대리 항목: {r.proxy}", r.note) if x]
    return s + "".join(f" · {x}" for x in extra)


def _check(r) -> str:
    m = r.part_mtbf_h
    if r.category in STRUCTURAL and not r.wear and round(m) < 1e5:
        return f"검토 필요: 구조·체결 부품 MTBF {_n(m)} h < 100 000 h"
    if m < YEAR_H:
        return f"마모 부품: {r.wear}" if r.wear else f"검토 필요: MTBF {_n(m)} h < 1년(8 760 h)"
    return "정상"


def _n(x: float) -> str:
    """큰 수를 세 자리씩 띄운다(8 760)."""
    return f"{x:,.0f}".replace(",", " ")


def equipment_prior(df: pd.DataFrame, codes: Mapping[str, str]) -> pd.DataFrame:
    """장비별 사전 고장률·MTBF. codes = {장비 ID: LCN 1글자}."""
    top = df[df.level == 1].set_index("lcn")
    rows = []
    for eq, code in codes.items():
        lam = float(top.loc[code, "lambda_total"])
        rows.append({"equipment_id": eq, "lcn": code, "prior_lambda_per_h": lam, "prior_mtbf": 1 / lam,
                     "n_parts": int(((df.lcn.str[0] == code) & (df.method != "")).sum())})
    return pd.DataFrame(rows)


def mode_lambda(df: pd.DataFrame) -> pd.Series:
    """FMECA 고장 모드에 연결된 부품 고장률 합(참고용)."""
    m = df[df["mode"].fillna("") != ""]
    return m.groupby("mode").lambda_contrib.sum()


def _cum_qty(lcn: str, qty: Mapping[str, int]) -> int:
    n, x = 1, lcn
    while x:
        n *= qty[x]
        x = parent(x)
    return n
