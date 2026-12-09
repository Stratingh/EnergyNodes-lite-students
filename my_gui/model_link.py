"""The link between the GUI and the model.

The GUI keeps the scenario as plain data: a dict of the same shape as a saved JSON file,
``{"wacc": 0.04, "nodes": [{"type": "SolarPV", "name": "...", "params": {...}}, ...]}``.
These helpers read and change that data, and run the model on it.

The GUI never computes an energy balance or a KPI itself: every number comes from
results.py. Everything here is plain Python, so it can be tested without a browser
(tests/test_my_gui.py).
"""
from __future__ import annotations

import copy
import json
import math

import numpy as np
import pandas as pd

from powernodes_lite import run
from powernodes_lite.nodes import NODE_TYPES
from powernodes_lite.results import Results
from powernodes_lite.scenario_io import fields, scenario_from_dict, scenario_to_dict

# Node categories that get a slider for their size on the dashboard.
SIZED_CATEGORIES = ("source", "converter", "storage")


# --- the scenario as data ----------------------------------------------------------------
def example_scenario() -> dict:
    """The example village from scenario.py, as plain data."""
    from scenario import SCENARIO
    return scenario_to_dict(SCENARIO)


def run_scenario(data: dict) -> Results:
    """Build fresh nodes from the scenario data and simulate one year.

    Fresh nodes every time, so no state (such as a battery's charge) leaks from one run
    into the next. Impossible input raises ValueError with a message naming the node.
    """
    nodes, wacc = scenario_from_dict(data)
    return run(nodes, wacc=wacc)


def node_fields(node: dict) -> list[dict]:
    """The input fields of one node in the scenario data (name, unit, default, ...)."""
    return fields(NODE_TYPES[node["type"]])


def set_value(data: dict, index: int, field: str, value) -> dict:
    """A copy of the scenario with one input changed (node ``index``, or "wacc")."""
    new = copy.deepcopy(data)
    if field == "wacc":
        new["wacc"] = value
    else:
        new["nodes"][index]["params"][field] = value
    return new


# --- which inputs go where ---------------------------------------------------------------
def size_inputs(data: dict) -> list[dict]:
    """The size inputs that get a slider: the required numbers of the sources,
    converters and storage (kWp, kW, kW heat, kWh)."""
    out = []
    for i, node in enumerate(data["nodes"]):
        if NODE_TYPES[node["type"]].category not in SIZED_CATEGORIES:
            continue
        for f in node_fields(node):
            if f["required"] and f["kind"] == "number":
                out.append({"index": i, "node": node["name"], "field": f["name"],
                            "unit": f["unit"]})
    return out


def other_inputs(data: dict) -> list[dict]:
    """All other number inputs, per node: they go under "advanced settings"."""
    sliders = {(s["index"], s["field"]) for s in size_inputs(data)}
    out = []
    for i, node in enumerate(data["nodes"]):
        for f in node_fields(node):
            if f["kind"] == "number" and (i, f["name"]) not in sliders:
                out.append({"index": i, "node": node["name"], "field": f["name"],
                            "unit": f["unit"], "optional": f["optional"]})
    return out


FRIENDLY_NAMES = {"kwp": "peak power", "kw": "power", "kw_heat": "heat capacity",
                  "kwh": "storage capacity", "annual_kwh": "yearly demand", "cop": "COP",
                  "wacc": "WACC"}


def label(field: str, unit: str = "") -> str:
    """A readable label for an input field, with its unit: 'peak power [kWp]'."""
    name = FRIENDLY_NAMES.get(field, field.replace("_", " "))
    return f"{name} [{unit}]" if unit and unit != "-" else name


def slider_max(value: float) -> float:
    """A round upper end for a size slider: about four times the starting value."""
    target = max(4 * float(value), 100.0)
    step = 10 ** math.floor(math.log10(target))
    return math.ceil(target / step) * step


# --- the Excel-like input table ----------------------------------------------------------
def inputs_table(data: dict) -> pd.DataFrame:
    """One row per node in merit order, one column per input field.

    A cell is empty when that node type has no such field. Text fields (carrier,
    profile) are shown but not meant to be edited in the table.
    """
    rows = []
    for node in data["nodes"]:
        row = {"node": node["name"], "type": node["type"]}
        row.update(node["params"])
        rows.append(row)
    df = pd.DataFrame(rows)
    df.index = pd.RangeIndex(1, len(df) + 1, name="order")
    # Sizes first, so they are visible without scrolling; text fields last.
    sizes = [f for f in ("annual_kwh", "kwp", "kw", "kw_heat", "kwh") if f in df.columns]
    text = [f for f in ("carrier", "profile") if f in df.columns]
    rest = [c for c in df.columns if c not in ["node", "type", *sizes, *text]]
    return df[["node", "type", *sizes, *rest, *text]]


def apply_table_edits(data: dict, edited_rows: dict) -> dict:
    """A copy of the scenario with the edits of the input table applied.

    ``edited_rows`` is what Streamlit's data editor reports: {row position: {column: value}}.
    Edits in a cell the node does not have are ignored. An emptied cell clears an optional
    field (such as the grid's max_kw); for a required field it is ignored.
    """
    new = copy.deepcopy(data)
    for pos, changes in edited_rows.items():
        node = new["nodes"][int(pos)]
        known = {f["name"]: f for f in node_fields(node)}
        for field, value in changes.items():
            if field not in known or known[field]["kind"] != "number":
                continue
            empty = value is None or (isinstance(value, float) and math.isnan(value))
            if empty:
                if known[field]["optional"]:
                    node["params"][field] = None
                continue
            node["params"][field] = float(value)
    return new


# --- saving and opening ------------------------------------------------------------------
def scenario_to_json(data: dict) -> str:
    return json.dumps(data, indent=2)


def scenario_from_json(text: str) -> dict:
    """Read a scenario file. Raises ValueError if it is not a usable scenario."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"this is not a valid JSON file ({err})") from None
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        raise ValueError("this file has no list of nodes; is it a PowerNodes Lite scenario?")
    scenario_from_dict(data)   # check every node now, so a bad file is refused as a whole
    data.setdefault("wacc", 0.04)
    return data


# --- the time axis -----------------------------------------------------------------------
def hour_dates() -> pd.DatetimeIndex:
    """A date and time for each of the 8760 hours: 2024 without 29 February, like the
    weather data (see powernodes_lite/data.py)."""
    hours = pd.date_range("2024-01-01", periods=366 * 24, freq="h")
    return hours[~((hours.month == 2) & (hours.day == 29))]


def mwh_per_hour(series: np.ndarray) -> np.ndarray:
    """kWh per hour to MWh per hour (= MW), for plotting only."""
    return np.asarray(series) / 1000.0
