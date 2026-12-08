"""Physics checks: these must hold for any scenario, whatever the numbers."""
import numpy as np
import pytest

from powernodes_lite import (Battery, Demand, Grid, HeatPump, SolarPV, ELECTRICITY, GAS, HEAT,
                             run)
from scenario import SCENARIO


@pytest.fixture(scope="module")
def village():
    return run(SCENARIO)


def test_energy_balance_closes_per_carrier(village):
    """production + import + unserved = consumption + export + dumped, for every carrier."""
    bal = village.balance()
    for c in village.carriers:
        row = bal.loc[c]
        supply = row["production [MWh]"] + row["import [MWh]"] + row["unserved [MWh]"]
        use = row["consumption [MWh]"] + row["export [MWh]"] + row["dumped [MWh]"]
        assert supply == pytest.approx(use, rel=1e-9), c


def test_grid_leaves_nothing_unserved(village):
    for c in village.carriers:
        assert np.allclose(village.residual(c), 0.0, atol=1e-6), c


def test_demand_alone_gives_negative_nls_and_unserved_demand():
    res = run([Demand("d", ELECTRICITY, annual_kwh=1_000_000)])
    assert (res.nls(ELECTRICITY) < 0).all()                      # NLS < 0 is a deficit
    assert res.balance().loc[ELECTRICITY, "unserved [MWh]"] == pytest.approx(1000.0)


def test_heat_pump_uses_heat_divided_by_cop():
    res = run([Demand("heat", HEAT, annual_kwh=5_000_000, profile="nedu_gas"),
               HeatPump("hp", kw_heat=10_000, cop=4.0)])
    heat = res.flows[("hp", HEAT)]
    elec = res.flows[("hp", ELECTRICITY)]
    assert heat.sum() == pytest.approx(5_000_000)
    assert np.allclose(elec, -heat / 4.0)


def test_battery_stays_within_capacity_and_conserves_energy():
    bat = Battery("bat", kwh=500, kw=200, roundtrip_efficiency=0.81, initial_soc=0.5)
    res = run([Demand("d", ELECTRICITY, annual_kwh=1_000_000), SolarPV("pv", kwp=1_000), bat,
               Grid("grid", ELECTRICITY, import_price=0.25)])
    flow = res.flows[("bat", ELECTRICITY)]
    assert bat.soc_kwh.min() >= -1e-9 and bat.soc_kwh.max() <= 500 + 1e-9
    assert np.abs(flow).max() <= 200 + 1e-9
    charged, discharged = -flow[flow < 0].sum(), flow[flow > 0].sum()
    stored = bat.soc_kwh[-1] - 250
    assert charged * 0.9 - discharged / 0.9 == pytest.approx(stored, abs=1e-6)


def test_merit_order_matters():
    """A battery placed after the grid never sees a surplus or deficit, so it does nothing."""
    nodes = [Demand("d", ELECTRICITY, annual_kwh=1_000_000), SolarPV("pv", kwp=1_000),
             Grid("grid", ELECTRICITY, import_price=0.25),
             Battery("bat", kwh=500, kw=200)]
    res = run(nodes)
    assert np.allclose(res.flows[("bat", ELECTRICITY)], 0.0)


def test_zero_size_node_does_nothing_and_costs_nothing():
    res = run([SolarPV("pv", kwp=0, capex_per_unit=900), Grid("g", ELECTRICITY, import_price=0.2)])
    assert np.allclose(res.flows[("pv", ELECTRICITY)], 0.0)
    assert res.economics().loc["pv", "capex [kEUR]"] == 0.0


@pytest.mark.parametrize("make, field", [
    (lambda: HeatPump("hp", kw_heat=100, cop=0), "cop"),
    (lambda: Battery("bat", kwh=-5, kw=1), "kwh"),
    (lambda: SolarPV("pv", kwp=10, performance_ratio=1.5), "performance_ratio"),
])
def test_impossible_input_is_rejected_with_node_and_field(make, field):
    with pytest.raises(ValueError, match=field):
        make()


def test_duplicate_names_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        run([Grid("g", GAS, import_price=0.1), Grid("g", GAS, import_price=0.1)])
