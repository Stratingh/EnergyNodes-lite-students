# PowerNodes Lite

A small Python version of the PowerNodes Excel model. A local energy system is a list of
independent nodes (demand, PV, wind, heat pump, boiler, battery, grid). They are coupled only
through one hourly balance per energy carrier: the Net Load Signal (NLS). One run is one year
of 8760 hours with KNMI 2024 weather. The users are energy students who know the Excel model
well and are new to Python.

## Commands

Setup is one command with any Python 3.10+: `python setup_env.py` (Windows: `py setup_env.py`).
It creates the project environment `.venv`, installs `requirements.txt` (and
`my_gui/requirements.txt` if present), runs the tests and the example village. Use that
environment's Python for everything else: `.venv\Scripts\python.exe` on Windows,
`.venv/bin/python` on macOS and Linux. Never install packages into the computer's own Python.

```
<venv-python> run.py                    # run scenario.py, write output/report.html
<venv-python> -m pytest -q              # all tests, a few seconds
<venv-python> tests/update_snapshot.py  # ONLY when a change is meant to alter results
```

## Where things are

- `powernodes_lite/nodes.py`: one class per technology. Read its module docstring first.
- `powernodes_lite/engine.py`: the hour-by-hour merit-order walk.
- `powernodes_lite/results.py`: every KPI is derived here from the hourly flows, nowhere else.
- `scenario.py`: the example village. The order of the list is the merit order.
- `powernodes_lite/scenario_io.py`: scenarios as JSON (save, open), and `library()`: every
  node type with its input fields, units and defaults, read from the node constructors.

- `START_HERE.md`: when a student asks to set up or run the project, follow this guide.
- `BUILD_YOUR_GUI.md`: when a student wants to build their own GUI, follow this guide
  (both are started with the prompt in `STARTPROMPT.md`). Their GUI goes in `my_gui/`, their
  answers in `GUI_PLAN.md`.

## Rules of the model

- Nodes never reference each other. A node only reads and changes the NLS of its carriers.
- Sign convention: NLS < 0 is a deficit, NLS > 0 a surplus. Production +, consumption -.
- Energy is kWh per hour. The time step is one hour, so kW and kWh/h are the same number.
- Balance per carrier: production + import + unserved = consumption + export + dumped.
- A new carrier is just a new string, such as "hydrogen". Add a colour in `report.py`.
- Impossible input is rejected in the node constructor with `self._check`, naming the field.
- Every constructor argument is stored as an attribute with the same name (`self.kwp = kwp`).
  A new `Node` subclass then appears in `scenario_io.library()` by itself.

## Definition of done

- `<venv-python> -m pytest -q` passes. Show the command and its output.
- A new node gets a test that checks its energy balance.
- If the numbers of the example village change, say so, explain why in energy terms and show
  before and after. Never edit a test or the snapshot just to make it pass.
- Keep the code readable for a beginner: plain classes, short functions, comments that
  explain the physics. No new dependencies without asking.

## Decisions

Physics, units, parameter values and KPI definitions are the user's decision: propose an
option and explain it, then ask. Code structure is yours to decide; state what you chose.
