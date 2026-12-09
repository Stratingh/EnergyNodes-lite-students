# PowerNodes Lite

A small, readable Python version of the PowerNodes idea: a local energy system as a set of
independent nodes, coupled through one hourly balance per energy carrier, the
**Net Load Signal (NLS)**. Built for the lecture *Building energy models in Python with AI*.

All parameter values in `scenario.py` are illustrative values for teaching, not validated data.

## Get started

**With an AI assistant (one prompt):** open an empty folder in Claude Code and paste the prompt
from [`STARTPROMPT.md`](STARTPROMPT.md). The assistant gets the code, sets everything up inside
the project folder, runs the model, shows the report, and then helps you build your own GUI.

**By hand:** with Python 3.10 or newer,

```
python setup_env.py              # Windows: py setup_env.py
```

creates a private environment in `.venv`, installs the packages, runs the tests and the example
village, and writes `output/report.html`. The first time takes a few minutes. Afterwards:

```
.venv\Scripts\python.exe run.py          # macOS/Linux: .venv/bin/python run.py
.venv\Scripts\python.exe -m pytest -q    # checks the physics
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

## Build your own GUI

Want to design a GUI yourself, Excel-like or as a dashboard? Open the repository in an AI coding
assistant and paste the prompt from [`STARTPROMPT.md`](STARTPROMPT.md). The assistant follows
[`BUILD_YOUR_GUI.md`](BUILD_YOUR_GUI.md): it asks what you want to see and how it should look,
compares Python packages such as Streamlit, Dash and Shiny with you, and then builds your GUI in
small steps that you check along the way.

## My GUI

A Streamlit dashboard in [`my_gui/`](my_gui/), planned in [`GUI_PLAN.md`](GUI_PLAN.md). Install
it once (adds Streamlit to `.venv` and reruns the tests), then start it from the project folder:

```
python setup_env.py                                  # Windows: py setup_env.py
.venv\Scripts\python.exe -m streamlit run my_gui/app.py   # macOS/Linux: .venv/bin/python
```

It opens at <http://localhost:8501>. Stop it with Ctrl+C in the terminal.

- **Dashboard tab**: sliders for the sizes on the left, the total annual cost, local share,
  import, export and peak import per carrier, the Net Load Signal over the year, the load
  duration curve and the battery state of charge.
- **Table tab**: every input in one editable table (rows in merit order), the energy balance
  per carrier and the costs per node.
- **Advanced settings** (left): every other input, including the WACC.
- **Scenario file** (left): save the scenario as JSON, open one, or reset to the example village.

Every number comes from `powernodes_lite/results.py`; the GUI only shows it. The helpers in
`my_gui/model_link.py` are tested in `tests/test_my_gui.py`.

## Change the village

Edit `scenario.py`: change a number, add a node, or move a node up or down the list to change
the merit order. Then run `run.py` again with the environment's Python (see Get started).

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
