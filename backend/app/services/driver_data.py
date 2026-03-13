import csv
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple, Optional


DRIVER_DATA_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "driver_data"
    / "driver_data.csv"
)


@lru_cache(maxsize=1)
def _load_driver_rows() -> List[Dict[str, str]]:
    if not DRIVER_DATA_PATH.exists():
        return []

    rows: List[Dict[str, str]] = []
    with DRIVER_DATA_PATH.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            rows.append(row)
    return rows


def get_driver_history(company: str, driver_name: str) -> List[Tuple[str, float]]:
    history: List[Tuple[str, float]] = []

    for row in _load_driver_rows():
        if row.get("company") != company or row.get("driver_name") != driver_name:
            continue
        period = row.get("period")
        value = row.get("value")
        if not period:
            continue
        try:
            parsed_value = float(value) if value is not None else 0.0
        except (TypeError, ValueError):
            continue
        history.append((period, parsed_value))

    history.sort(key=lambda item: item[0])
    return history


def get_latest_driver_value(company: str, driver_name: str) -> Optional[float]:
    history = get_driver_history(company, driver_name)
    if not history:
        return None
    return history[-1][1]


def get_driver_growth_rate(company: str, driver_name: str, lookback_periods: int = 12) -> float:
    history = get_driver_history(company, driver_name)
    if len(history) < 2:
        return 0.0

    latest = history[-1][1]
    reference_index = max(0, len(history) - 1 - lookback_periods)
    reference = history[reference_index][1]

    if reference <= 0:
        return 0.0

    return (latest - reference) / reference