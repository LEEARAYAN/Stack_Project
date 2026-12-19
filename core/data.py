"""데이터 로더 (개발 단계 2-0). 저장은 CSV만 쓴다(2026.12.16. 결정).

- load(name): data/processed/<name>.csv
- config(name): config/<name>.yaml
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CONFIG = ROOT / "config"


def load(name: str) -> pd.DataFrame:
    path = PROCESSED / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} 없음. 먼저 python scripts/build_dataset.py 실행")
    return pd.read_csv(path, encoding="utf-8-sig")


@lru_cache(maxsize=None)
def config(name: str) -> dict:
    with open(CONFIG / f"{name}.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def production_days(measure: pd.DataFrame) -> list[str]:
    """측정이 있는 생산일(문자열 YYYY-MM-DD) 목록."""
    return sorted(measure["production_date"].unique())
