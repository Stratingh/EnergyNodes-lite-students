"""The example village: 1000 households, solar, wind, a heat pump and a battery.

The ORDER of the list is the merit order: each node sees the NLS left by the nodes
above it. Demands first, then must-run renewables, then converters, storage, and the
grids last.

All numbers are illustrative values for teaching, not validated data.
"""
from powernodes_lite import (Battery, Demand, GasBoiler, Grid, HeatPump, SolarPV, WindTurbine,
                             ELECTRICITY, GAS, HEAT)

HOUSEHOLDS = 1000

SCENARIO = [
    Demand("households electricity", ELECTRICITY, annual_kwh=HOUSEHOLDS * 2_900,
           profile="electricity_demand_factor"),
    Demand("households heat", HEAT, annual_kwh=HOUSEHOLDS * 10_500, profile="nedu_gas"),

    SolarPV("solar roofs", kwp=3_000, capex_per_unit=900, opex_fraction=0.01, lifetime_years=25),
    WindTurbine("wind turbine", kw=2_000, hub_height_m=100, capex_per_unit=1_400,
                opex_fraction=0.03, lifetime_years=20),

    HeatPump("heat pump", kw_heat=3_000, cop=3.5, capex_per_unit=800, opex_fraction=0.02,
             lifetime_years=20),
    GasBoiler("gas boiler", kw_heat=6_000, efficiency=0.95, capex_per_unit=100,
              opex_fraction=0.02, lifetime_years=20),

    Battery("battery", kwh=4_000, kw=1_000, roundtrip_efficiency=0.9, capex_per_unit=350,
            opex_fraction=0.01, lifetime_years=15),

    Grid("electricity grid", ELECTRICITY, import_price=0.25, export_price=0.05),
    Grid("gas grid", GAS, import_price=0.10),
]
