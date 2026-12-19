"""FMECA 치명도 (MIL-STD-1629A Task 102)와 위험 등급 (MIL-STD-882E).

- 고장 모드 치명도 수 Cm = β × α × λp × t
- 품목 치명도 수 Cr = 같은 심각도 범주의 Cm 합
"""
from __future__ import annotations

from typing import Iterable, Mapping

SEVERITY_CATEGORIES = ("I", "II", "III", "IV")

BETA_DEFAULT = {"actual_loss": 1.0, "probable_loss": 0.5, "possible_loss": 0.05, "no_effect": 0.0}


def mode_criticality(beta: float, alpha: float, lambda_p: float, t: float) -> float:
    if not 0 <= beta <= 1 or not 0 <= alpha <= 1:
        raise ValueError("β와 α는 0~1 사이여야 한다")
    return beta * alpha * lambda_p * t


def item_criticality(modes: Iterable[Mapping], key: str = "equipment_id") -> dict:
    """modes: {key, 'severity_cat', 'cm'} 목록 → {(장비, 범주): Cr}."""
    out: dict = {}
    for m in modes:
        k = (m[key], m["severity_cat"])
        out[k] = out.get(k, 0.0) + m["cm"]
    return out


def check_alpha(modes: Iterable[Mapping], key: str = "equipment_id", tol: float = 1e-6) -> dict:
    """장비별 α 합이 1인지 확인한다."""
    sums: dict = {}
    for m in modes:
        sums[m[key]] = sums.get(m[key], 0.0) + m["alpha"]
    return {k: abs(v - 1) <= tol for k, v in sums.items()}


# MIL-STD-882E 표 III 위험 평가 행렬: (발생 가능성, 심각도) → 위험 등급
_RAC = {
    "A": ("High", "High", "Serious", "Medium"),
    "B": ("High", "High", "Serious", "Medium"),
    "C": ("High", "Serious", "Medium", "Low"),
    "D": ("Serious", "Medium", "Medium", "Low"),
    "E": ("Medium", "Medium", "Medium", "Low"),
}


def risk_assessment_code(severity: int, probability: str) -> str:
    """severity 1(재앙적)~4(무시), probability A(빈번)~F(제거됨)."""
    if probability == "F":
        return "Eliminated"
    return _RAC[probability][severity - 1]
