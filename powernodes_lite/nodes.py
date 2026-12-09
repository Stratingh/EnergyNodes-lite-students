"""The PowerNodes: one class per technology.

Every node follows the same small contract, so the engine never needs to know which
technology it is talking to:

- ``carriers``   the energy carriers the node touches, e.g. ("heat", "electricity").
- ``prepare(ctx)``  called once before the year starts: read weather or profiles,
                  reset internal state (such as a battery's state of charge).
- ``step(h, nls)``  called once per hour ``h``. ``nls`` is the running Net Load Signal
                  per carrier in kWh for this hour, as left by the nodes before this one
                  in the merit order. The node returns what it adds to (+) or takes from
                  (-) each carrier, as ``{carrier: kWh}``.
- Every constructor argument is stored as an attribute with the same name
  (``self.kwp = kwp``). Scenario files (``scenario_io.py``) read the values back that
  way, and list the input fields from the constructor's arguments and defaults.

Every subclass of ``Node`` is registered in ``NODE_TYPES`` automatically, so a new
technology appears in ``scenario_io.library()`` without any other change, and so in
any GUI that builds its palette and forms from that library.

Sign convention (as in the Excel): NLS < 0 is a deficit (demand still to be covered),
NLS > 0 is a surplus. Production is positive, consumption is negative.

Nodes never refer to each other. A heat pump does not know which node creates the heat
demand; it only sees the heat NLS. That is what makes nodes easy to add and remove.

Time step: one hour, so a power in kW equals an energy in kWh per step.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ELECTRICITY = "electricity"
HEAT = "heat"
GAS = "gas"


NODE_TYPES: dict[str, type] = {}   # class name -> class, filled by Node.__init_subclass__


@dataclass
class Context:
    """Everything a node may read in ``prepare``."""
    weather: pd.DataFrame   # ghi [W/m2], windspeed [m/s at 10 m], temperature [C]
    profiles: pd.DataFrame  # demand shapes, each column sums to 1


class Node:
    """Base class. Subclasses set ``category`` and ``carriers`` and implement ``step``."""

    category = "source"  # demand | source | converter | storage | grid
    carriers: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        NODE_TYPES[cls.__name__] = cls

    def __init__(self, name: str, capex_per_unit: float = 0.0, opex_fraction: float = 0.0,
                 lifetime_years: float = 25.0):
        """capex_per_unit: EUR per unit of ``size`` (kW, kWp or kWh).
        opex_fraction: yearly operation and maintenance as a fraction of CAPEX."""
        self.name = name
        self.capex_per_unit = self._check("capex_per_unit", capex_per_unit)
        self.opex_fraction = self._check("opex_fraction", opex_fraction, maximum=1.0)
        self.lifetime_years = self._check("lifetime_years", lifetime_years, minimum=1.0)

    # --- the contract --------------------------------------------------------------------
    def prepare(self, ctx: Context) -> None:
        """Precompute series and reset state. Default: nothing to do."""

    def step(self, h: int, nls: dict[str, float]) -> dict[str, float]:
        raise NotImplementedError(f"{type(self).__name__} must implement step()")

    # --- economics -----------------------------------------------------------------------
    @property
    def size(self) -> float:
        """Installed size in the unit the CAPEX is given per (kW, kWp or kWh)."""
        return 0.0

    @property
    def capex_eur(self) -> float:
        return self.size * self.capex_per_unit

    def annual_cost_eur(self, wacc: float) -> float:
        """Annualised CAPEX (capital recovery factor) plus yearly O&M."""
        n = self.lifetime_years
        crf = 1 / n if wacc == 0 else wacc / (1 - (1 + wacc) ** -n)
        return self.capex_eur * (crf + self.opex_fraction)

    # --- input checks --------------------------------------------------------------------
    def _check(self, field: str, value: float, minimum: float = 0.0,
               maximum: float | None = None, above_minimum: bool = False) -> float:
        """Reject impossible input before computing, naming the node and the field."""
        value = float(value)
        too_low = value <= minimum if above_minimum else value < minimum
        if too_low or (maximum is not None and value > maximum):
            limit = f"> {minimum}" if above_minimum else f">= {minimum}"
            if maximum is not None:
                limit += f" and <= {maximum}"
            raise ValueError(f"{self.name}: {field} = {value} is not allowed (must be {limit})")
        return value

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r})"


# ---------------------------------------------------------------------------------------
# Demand
# ---------------------------------------------------------------------------------------
class Demand(Node):
    """A yearly demand on one carrier, spread over the year by a profile column."""

    category = "demand"

    def __init__(self, name: str, carrier: str, annual_kwh: float,
                 profile: str = "electricity_demand_factor", **economics):
        super().__init__(name, **economics)
        self.carrier = carrier
        self.carriers = (carrier,)
        self.annual_kwh = self._check("annual_kwh", annual_kwh)
        self.profile = profile

    def prepare(self, ctx):
        if self.profile not in ctx.profiles:
            raise ValueError(f"{self.name}: profile '{self.profile}' not found; "
                             f"available: {list(ctx.profiles.columns)}")
        self.series = self.annual_kwh * ctx.profiles[self.profile].to_numpy()

    def step(self, h, nls):
        return {self.carrier: -self.series[h]}


# ---------------------------------------------------------------------------------------
# Sources (must-run: they produce whatever the weather gives)
# ---------------------------------------------------------------------------------------
class SolarPV(Node):
    """PV panels. Output = kWp x irradiance / 1000 W/m2 x performance ratio."""

    carriers = (ELECTRICITY,)

    def __init__(self, name: str, kwp: float, performance_ratio: float = 0.85, **economics):
        super().__init__(name, **economics)
        self.kwp = self._check("kwp", kwp)
        self.performance_ratio = self._check("performance_ratio", performance_ratio, maximum=1.0)

    @property
    def size(self):
        return self.kwp

    def prepare(self, ctx):
        per_kwp = ctx.weather["ghi"].to_numpy() / 1000.0 * self.performance_ratio
        self.series = self.kwp * np.clip(per_kwp, 0.0, 1.0)

    def step(self, h, nls):
        return {ELECTRICITY: self.series[h]}


class WindTurbine(Node):
    """Wind turbine with a simple power curve.

    Wind speed is measured at 10 m and scaled to hub height with the power law
    v_hub = v_10 * (hub_height / 10) ** shear. Between cut-in and rated speed the output
    rises with the cube of the wind speed; above cut-out the turbine stops.
    """

    carriers = (ELECTRICITY,)

    def __init__(self, name: str, kw: float, hub_height_m: float = 100.0,
                 cut_in_ms: float = 3.0, rated_ms: float = 12.0, cut_out_ms: float = 25.0,
                 shear: float = 1 / 7, **economics):
        super().__init__(name, **economics)
        self.kw = self._check("kw", kw)
        self.hub_height_m = self._check("hub_height_m", hub_height_m, above_minimum=True)
        self.cut_in_ms = self._check("cut_in_ms", cut_in_ms)
        self.rated_ms = self._check("rated_ms", rated_ms, minimum=self.cut_in_ms,
                                    above_minimum=True)
        self.cut_out_ms = self._check("cut_out_ms", cut_out_ms, minimum=self.rated_ms)
        self.shear = self._check("shear", shear, maximum=1.0)

    @property
    def size(self):
        return self.kw

    def prepare(self, ctx):
        v = ctx.weather["windspeed"].to_numpy() * (self.hub_height_m / 10.0) ** self.shear
        per_kw = np.zeros_like(v)
        ramp = (v >= self.cut_in_ms) & (v < self.rated_ms)
        per_kw[ramp] = ((v[ramp] - self.cut_in_ms) / (self.rated_ms - self.cut_in_ms)) ** 3
        per_kw[(v >= self.rated_ms) & (v < self.cut_out_ms)] = 1.0
        self.series = self.kw * per_kw

    def step(self, h, nls):
        return {ELECTRICITY: self.series[h]}


# ---------------------------------------------------------------------------------------
# Converters (follow the deficit of the carrier they produce)
# ---------------------------------------------------------------------------------------
class HeatPump(Node):
    """Covers the heat deficit up to its capacity, using electricity: E = Q / COP."""

    category = "converter"
    carriers = (HEAT, ELECTRICITY)

    def __init__(self, name: str, kw_heat: float, cop: float = 3.5, **economics):
        super().__init__(name, **economics)
        self.kw_heat = self._check("kw_heat", kw_heat)
        self.cop = self._check("cop", cop, above_minimum=True)

    @property
    def size(self):
        return self.kw_heat

    def step(self, h, nls):
        heat = min(max(-nls.get(HEAT, 0.0), 0.0), self.kw_heat)
        return {HEAT: heat, ELECTRICITY: -heat / self.cop}


class GasBoiler(Node):
    """Covers the heat deficit up to its capacity, burning gas: G = Q / efficiency."""

    category = "converter"
    carriers = (HEAT, GAS)

    def __init__(self, name: str, kw_heat: float, efficiency: float = 0.95, **economics):
        super().__init__(name, **economics)
        self.kw_heat = self._check("kw_heat", kw_heat)
        self.efficiency = self._check("efficiency", efficiency, maximum=1.0, above_minimum=True)

    @property
    def size(self):
        return self.kw_heat

    def step(self, h, nls):
        heat = min(max(-nls.get(HEAT, 0.0), 0.0), self.kw_heat)
        return {HEAT: heat, GAS: -heat / self.efficiency}


# ---------------------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------------------
class Battery(Node):
    """Charges on an electricity surplus and discharges on a deficit.

    The round-trip efficiency is split evenly over charging and discharging
    (sqrt each way). The battery starts the year at ``initial_soc`` of its capacity.
    ``soc_kwh`` holds the stored energy at the end of every hour after a run.
    """

    category = "storage"
    carriers = (ELECTRICITY,)

    def __init__(self, name: str, kwh: float, kw: float, roundtrip_efficiency: float = 0.9,
                 initial_soc: float = 0.5, **economics):
        super().__init__(name, **economics)
        self.kwh = self._check("kwh", kwh)
        self.kw = self._check("kw", kw)
        self.roundtrip_efficiency = self._check("roundtrip_efficiency", roundtrip_efficiency,
                                                maximum=1.0, above_minimum=True)
        self.initial_soc = self._check("initial_soc", initial_soc, maximum=1.0)

    @property
    def size(self):
        return self.kwh

    def prepare(self, ctx):
        self.level = self.initial_soc * self.kwh
        self.soc_kwh = np.zeros(len(ctx.weather))

    def step(self, h, nls):
        eta = self.roundtrip_efficiency ** 0.5   # one-way efficiency
        balance = nls.get(ELECTRICITY, 0.0)
        if balance > 0:                          # surplus: charge
            flow = min(balance, self.kw, (self.kwh - self.level) / eta)
            self.level += flow * eta
            delta = -flow
        else:                                    # deficit: discharge
            flow = min(-balance, self.kw, self.level * eta)
            self.level -= flow / eta
            delta = flow
        self.soc_kwh[h] = self.level
        return {ELECTRICITY: delta}


# ---------------------------------------------------------------------------------------
# Grid (last in the merit order: imports the deficit, exports the surplus)
# ---------------------------------------------------------------------------------------
class Grid(Node):
    """Connection to a national network for one carrier.

    Imports whatever deficit is left and exports whatever surplus is left, up to
    ``max_kw`` (None = unlimited). What the grid cannot take stays in the NLS and is
    reported as unserved demand or dumped surplus.
    """

    category = "grid"

    def __init__(self, name: str, carrier: str, import_price: float, export_price: float = 0.0,
                 max_kw: float | None = None, **economics):
        super().__init__(name, **economics)
        self.carrier = carrier
        self.carriers = (carrier,)
        self.import_price = self._check("import_price", import_price)   # EUR/kWh
        self.export_price = float(export_price)                         # EUR/kWh, may be < 0
        self.max_kw = None if max_kw is None else self._check("max_kw", max_kw)

    def step(self, h, nls):
        exchange = -nls.get(self.carrier, 0.0)   # + import, - export
        if self.max_kw is not None:
            exchange = float(np.clip(exchange, -self.max_kw, self.max_kw))
        return {self.carrier: exchange}
