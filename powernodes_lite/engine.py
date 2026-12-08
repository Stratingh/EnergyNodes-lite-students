"""The merit-order engine: the Python version of walking through the Excel sheets.

For every hour the engine starts each carrier's Net Load Signal at zero and lets the
nodes act one after another, in the order of the scenario list (the merit order):

    NLS_out = NLS_in + production - consumption

Every node's contribution is stored, so all results (NLS, duration curves, energy
balance, costs) are derived afterwards from the same numbers, in ``results.py``.
"""
from __future__ import annotations

import numpy as np

from .data import HOURS, load_profiles, load_weather
from .nodes import Context, Node
from .results import Results


def run(nodes: list[Node], wacc: float = 0.04) -> Results:
    """Simulate one year, hour by hour, in the order of ``nodes``."""
    _check_scenario(nodes, wacc)
    ctx = Context(weather=load_weather(), profiles=load_profiles())
    for node in nodes:
        node.prepare(ctx)

    carriers = sorted({c for node in nodes for c in node.carriers})
    flows = {(node.name, c): np.zeros(HOURS) for node in nodes for c in node.carriers}

    for h in range(HOURS):
        nls = dict.fromkeys(carriers, 0.0)
        for node in nodes:
            for carrier, kwh in node.step(h, nls).items():
                if carrier not in nls:
                    raise ValueError(f"{node.name}: returned carrier '{carrier}' that is not "
                                     f"in its carriers {node.carriers}")
                nls[carrier] += kwh
                flows[(node.name, carrier)][h] = kwh

    return Results(nodes=nodes, carriers=carriers, flows=flows, wacc=wacc)


def _check_scenario(nodes: list[Node], wacc: float) -> None:
    if not nodes:
        raise ValueError("The scenario has no nodes.")
    names = [n.name for n in nodes]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        raise ValueError(f"Node names must be unique; duplicated: {duplicates}")
    if not 0 <= wacc < 1:
        raise ValueError(f"wacc = {wacc} is not allowed (must be >= 0 and < 1)")
