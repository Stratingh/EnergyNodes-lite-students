"""Input data: one year of hourly weather and normalised demand profiles.

Both files have 8760 rows, one per hour. 2024 is a leap year; the files leave out
29 February so that every year has 8760 hours (a simplification).

- data/weather_knmi_2024.csv  KNMI hourly station data (open data, credit KNMI):
    ghi          global horizontal irradiance, W/m2 (hourly mean)
    windspeed    m/s at 10 m height
    temperature  degrees C
- data/demand_profiles_nl.csv  Dutch standard profiles (NEDU); each column sums to 1:
    electricity_demand_factor   household electricity
    nedu_gas                    household gas use, used here as the shape of heat demand
    nedu_htw                    hot tap water
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HOURS = 8760


def _read(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / name, encoding="utf-8-sig")
    if len(df) != HOURS:
        raise ValueError(f"{name}: expected {HOURS} rows, found {len(df)}")
    return df


def load_weather() -> pd.DataFrame:
    """Hourly weather: columns ghi [W/m2], windspeed [m/s at 10 m], temperature [C]."""
    return _read("weather_knmi_2024.csv")


def load_profiles() -> pd.DataFrame:
    """Hourly demand shapes, each column renormalised to sum to exactly 1."""
    df = _read("demand_profiles_nl.csv")
    return df / df.sum()
