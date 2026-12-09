"""Results: every number is derived from one place, the hourly flows of the run.

``flows[(node, carrier)]`` is an array of 8760 values in kWh: + into the NLS
(production), - out of it (consumption). From that:

- NLS per carrier   = sum of all non-grid nodes (the balance the grid has to solve)
- import / export   = what the grid nodes did
- unserved / dumped = what is still left after the grid (should be zero with a grid)
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .nodes import Grid, Node


@dataclass
class Results:
    nodes: list[Node]
    carriers: list[str]
    flows: dict[tuple[str, str], np.ndarray]
    wacc: float

    # --- hourly series ---------------------------------------------------------------------
    def _sum(self, carrier: str, grid: bool | None = None) -> np.ndarray:
        """Sum of flows on a carrier; grid=False only local nodes, True only grids."""
        total = np.zeros(len(next(iter(self.flows.values()))))
        for node in self.nodes:
            is_grid = isinstance(node, Grid)
            if grid is not None and is_grid != grid:
                continue
            if (node.name, carrier) in self.flows:
                total += self.flows[(node.name, carrier)]
        return total

    def nls(self, carrier: str) -> np.ndarray:
        """Net Load Signal before the grid: < 0 deficit, > 0 surplus [kWh per hour]."""
        return self._sum(carrier, grid=False)

    def ldc(self, carrier: str) -> np.ndarray:
        """Load duration curve: the NLS sorted from largest surplus to largest deficit."""
        return np.sort(self.nls(carrier))[::-1]

    def grid_exchange(self, carrier: str) -> np.ndarray:
        """+ import, - export [kWh per hour]."""
        return self._sum(carrier, grid=True)

    def residual(self, carrier: str) -> np.ndarray:
        """What is left after every node: < 0 unserved demand, > 0 dumped surplus."""
        return self._sum(carrier)

    def storage_levels(self) -> dict[str, np.ndarray]:
        """Energy stored at the end of every hour [kWh], per storage node."""
        return {n.name: n.soc_kwh for n in self.nodes if hasattr(n, "soc_kwh")}

    def flows_frame(self) -> pd.DataFrame:
        """All hourly flows as one table, columns 'node | carrier'."""
        return pd.DataFrame({f"{n} | {c}": v for (n, c), v in self.flows.items()})

    # --- yearly tables ---------------------------------------------------------------------
    def balance(self) -> pd.DataFrame:
        """Energy balance per carrier in MWh per year.

        production + import + unserved = consumption + export + dumped
        """
        rows = {}
        for c in self.carriers:
            local = [v for (n, cc), v in self.flows.items()
                     if cc == c and not isinstance(self._node(n), Grid)]
            local = np.array(local) if local else np.zeros((1, 1))
            grid, res = self.grid_exchange(c), self.residual(c)
            consumption = -local[local < 0].sum()
            imported = grid[grid > 0].sum()
            unserved = -res[res < 0].sum()
            rows[c] = {
                "consumption": consumption,
                "production": local[local > 0].sum(),
                "import": imported,
                "export": -grid[grid < 0].sum(),
                "unserved": unserved,
                "dumped": res[res > 0].sum(),
                "peak import [kW]": max(grid.max(), 0.0),
                "local share [%]": 100 * (1 - (imported + unserved) / consumption)
                if consumption > 0 else np.nan,
            }
        df = pd.DataFrame(rows).T.astype(float) + 0.0   # + 0.0 turns -0.0 into 0.0
        mwh = ["consumption", "production", "import", "export", "unserved", "dumped"]
        df[mwh] = df[mwh] / 1000.0
        return df.rename(columns={c: f"{c} [MWh]" for c in mwh})

    def economics(self) -> pd.DataFrame:
        """Per node: size, CAPEX and annual cost; grid nodes add their energy bill."""
        rows = []
        for node in self.nodes:
            row = {"node": node.name, "type": type(node).__name__, "size": node.size,
                   "capex [kEUR]": node.capex_eur / 1000,
                   "annual cost [kEUR/yr]": node.annual_cost_eur(self.wacc) / 1000}
            if isinstance(node, Grid):
                g = self.flows[(node.name, node.carrier)]
                bill = g[g > 0].sum() * node.import_price + g[g < 0].sum() * node.export_price
                row["annual cost [kEUR/yr]"] += bill / 1000
            rows.append(row)
        return pd.DataFrame(rows).set_index("node")

    def kpis(self) -> dict[str, float]:
        """A few headline numbers, also used by the snapshot test."""
        bal, eco = self.balance(), self.economics()
        out = {"total capex [kEUR]": eco["capex [kEUR]"].sum(),
               "total annual cost [kEUR/yr]": eco["annual cost [kEUR/yr]"].sum()}
        for c in self.carriers:
            for col in ["consumption [MWh]", "import [MWh]", "export [MWh]",
                        "unserved [MWh]", "dumped [MWh]", "local share [%]"]:
                out[f"{c} {col}"] = float(bal.loc[c, col])
        return out

    def summary(self) -> str:
        with pd.option_context("display.float_format", "{:,.1f}".format,
                               "display.width", 160, "display.max_columns", 20):
            return (f"Energy balance per carrier\n{self.balance()}\n\n"
                    f"Economics (WACC {self.wacc:.1%})\n{self.economics()}")

    def _node(self, name: str) -> Node:
        return next(n for n in self.nodes if n.name == name)
