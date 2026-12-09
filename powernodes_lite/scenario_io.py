"""Scenarios as plain data (for saving to a JSON file, and for a GUI).

A scenario is ``{"wacc": 0.04, "nodes": [{"type": "SolarPV", "name": "...", "params": {...}}]}``,
the list in merit order. Nothing here is written by hand per node type: the input fields
of a type are read from its constructor (argument names and defaults), and the values of a
node from its attributes of the same name. A new Node subclass therefore needs no change here.
"""
from __future__ import annotations

import inspect

import numpy as np

from .data import load_profiles
from .nodes import NODE_TYPES, Node
from .report import CARRIER_COLORS
from .results import Results

ECONOMIC_FIELDS = ("capex_per_unit", "opex_fraction", "lifetime_years")

# Units shown next to an input field, by argument name, then by the end of the name.
UNITS = {"kwp": "kWp", "kw": "kW", "kwh": "kWh", "annual_kwh": "kWh/yr", "kw_heat": "kW heat",
         "max_kw": "kW", "cop": "-", "import_price": "EUR/kWh", "export_price": "EUR/kWh",
         "capex_per_unit": "EUR per kW, kWp or kWh", "opex_fraction": "of CAPEX per yr",
         "lifetime_years": "yr", "shear": "-"}
SUFFIX_UNITS = {"_ms": "m/s", "_m": "m", "_kw": "kW", "_kwh": "kWh", "efficiency": "0-1",
                "ratio": "0-1", "soc": "0-1"}


def _unit(name: str) -> str:
    if name in UNITS:
        return UNITS[name]
    return next((u for s, u in SUFFIX_UNITS.items() if name.endswith(s)), "")


def _kind(name: str, default) -> str:
    if name == "carrier":
        return "carrier"
    if name == "profile":
        return "profile"
    return "text" if isinstance(default, str) else "number"


def fields(cls: type) -> list[dict]:
    """The input fields of a node type, from its constructor signature."""
    params = list(inspect.signature(cls.__init__).parameters.values())[2:]  # skip self, name
    out = []
    for p in params:
        if p.kind is p.VAR_KEYWORD:      # **economics: the arguments of Node.__init__
            out += [f for f in fields(Node) if f["name"] in ECONOMIC_FIELDS]
            continue
        default = None if p.default is p.empty else p.default
        out.append({"name": p.name, "default": default, "required": p.default is p.empty,
                    "optional": p.default is None,
                    "kind": _kind(p.name, default), "unit": _unit(p.name),
                    "group": "economic" if p.name in ECONOMIC_FIELDS else "technical"})
    return out


def library(example: list[Node] | None = None) -> dict:
    """Every node type with its input fields: what a GUI needs for a palette and forms."""
    example = example or []
    types = []
    for name, cls in NODE_TYPES.items():
        fs = fields(cls)
        sample = next((n for n in example if type(n) is cls), None)
        for f in fs:   # a palette node starts from the example's values, not from zero
            if sample is not None:
                f["default"] = getattr(sample, f["name"])
            elif f["required"]:
                f["default"] = "electricity" if f["kind"] == "carrier" else 0.0
        doc = inspect.getdoc(cls) or ""
        types.append({"type": name, "category": cls.category, "doc": doc.split("\n\n")[0],
                      "carriers": list(cls.carriers), "fields": fs})
    carriers = list(CARRIER_COLORS) + sorted({c for n in example for c in n.carriers}
                                             - set(CARRIER_COLORS))
    return {"types": types, "carriers": carriers, "colors": CARRIER_COLORS,
            "profiles": list(load_profiles().columns)}


def node_to_dict(node: Node) -> dict:
    return {"type": type(node).__name__, "name": node.name,
            "params": {f["name"]: getattr(node, f["name"]) for f in fields(type(node))}}


def scenario_to_dict(nodes: list[Node], wacc: float = 0.04) -> dict:
    return {"wacc": wacc, "nodes": [node_to_dict(n) for n in nodes]}


def scenario_from_dict(data: dict) -> tuple[list[Node], float]:
    """Build fresh node objects from scenario data. Raises ValueError on bad input."""
    nodes = []
    for i, item in enumerate(data.get("nodes", [])):
        kind, name = item.get("type"), str(item.get("name", "")).strip()
        if kind not in NODE_TYPES:
            raise ValueError(f"node {i + 1}: unknown type '{kind}'; known: {list(NODE_TYPES)}")
        if not name:
            raise ValueError(f"node {i + 1} ({kind}): the name is empty")
        allowed = {f["name"] for f in fields(NODE_TYPES[kind])}
        params = item.get("params", {})
        unknown = set(params) - allowed
        if unknown:
            raise ValueError(f"{name}: unknown field(s) {sorted(unknown)}")
        try:
            nodes.append(NODE_TYPES[kind](name, **params))
        except TypeError as err:   # e.g. a number given as text
            raise ValueError(f"{name}: {err}") from None
    return nodes, float(data.get("wacc", 0.04))


def _num(v) -> float | None:
    """A number for JSON: NaN (e.g. a share of zero consumption) becomes null."""
    v = float(v)
    return round(v, 3) if np.isfinite(v) else None


def _mwh(values: np.ndarray) -> list[float]:
    return [round(float(v) / 1000, 5) for v in values]


def results_to_dict(res: Results) -> dict:
    """Hourly series in MWh per hour, tables as lists of rows."""
    bal, eco = res.balance(), res.economics()
    return {
        "carriers": res.carriers,
        "nls": {c: _mwh(res.nls(c)) for c in res.carriers},
        "ldc": {c: _mwh(res.ldc(c)) for c in res.carriers},
        "flows": {f"{n} | {c}": _mwh(v) for (n, c), v in res.flows.items()},
        "storage": {n: _mwh(v) for n, v in res.storage_levels().items()},
        "balance": [{"carrier": c, **{k: _num(v) for k, v in row.items()}}
                    for c, row in bal.iterrows()],
        "economics": [{"node": n, **{k: (_num(v) if k != "type" else v)
                                     for k, v in row.items()}} for n, row in eco.iterrows()],
        "kpis": {k: _num(v) for k, v in res.kpis().items()},
    }
