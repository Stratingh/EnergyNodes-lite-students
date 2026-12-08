# PowerNodes Lite

A small, readable Python version of the PowerNodes idea: a local energy system as a set of
independent nodes, coupled through one hourly balance per energy carrier, the
**Net Load Signal (NLS)**. Built for the lecture *Building energy models in Python with AI*.

All parameter values in `scenario.py` are illustrative values for teaching, not validated data.

## Get started

```
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py                    # writes output/report.html
python -m pytest -q              # checks the physics
```

The lecture slides are in `lecture/index.html`; open the file in a browser.

## From Excel to Python

| In the Excel | In Python |
|---|---|
| a sheet per technology (PV, heat pump, ...) | a class per technology in `powernodes_lite/nodes.py` |
| a row per hour | the loop over 8760 hours in `powernodes_lite/engine.py` |
| `NLS_out = NLS_in + production - consumption` | `nls[carrier] += kwh` for each node in turn |
| the order of the sheets | the order of the list in `scenario.py` (the merit order) |
| input cells | arguments of a node, e.g. `HeatPump("heat pump", kw_heat=3000, cop=3.5)` |
| the RESULTS sheet | `powernodes_lite/results.py` and `output/report.html` |
| checking by hand | `tests/`: energy balance, sign convention, battery limits, snapshot |

## Change the village

Edit `scenario.py`: change a number, add a node, or move a node up or down the list to change
the merit order. Then run `python run.py` again.

## Add a technology

Write a class in `nodes.py` with `carriers` and a `step(h, nls)` method that returns what it adds
to (+) or takes from (-) each carrier in that hour. See the module docstring of `nodes.py` and
`HeatPump` as an example. Add a test to `tests/test_model.py`.

## Data

- `data/weather_knmi_2024.csv`: KNMI hourly weather, 2024 (open data; credit KNMI). 29 February
  is left out, so the year has 8760 hours.
- `data/demand_profiles_nl.csv`: Dutch NEDU standard profiles, normalised per column.

## Working with an AI assistant

`CLAUDE.md` is the briefing an AI coding assistant reads at the start of every session. It holds
what the code cannot tell: the purpose, the conventions, how to check the work. Keep it short
and keep it current.
