# GUI plan

Student: (name)        Date: 2026-12-09

## Purpose
User: me, to explore the model (1a)
Question it answers: how do the sizes of PV, wind and battery change the local share and the
import? (default)
What the user can change: every parameter of every node; the less common ones under
"advanced settings" (default)

## Style
Mix (4c): dashboard on the first tab, an Excel-like table of all inputs and results on a
second tab · in the browser (5a)

## Shown
Numbers, dashboard tab: local share per carrier [%] (6a), import and export per carrier [MWh]
(6b), peak import [kW] (6c), annual cost [k€/yr] (6f)
Plots, dashboard tab: Net Load Signal over the year per carrier (7a), load duration curve per
carrier (7c), battery state of charge (7d)
Table tab: all inputs; the full balance table per carrier, incl. unserved and dumped (6d);
cost per node (6g)
Units: yearly totals in MWh; dates on the time axis

## Behaviour
Runs: automatically after every change (10a)
Inputs: sliders for sizes and number fields for the rest on the dashboard tab, a spreadsheet-like
table on the table tab (11b + c)
Saving: save and open a scenario file, JSON (12b)
Look: English labels, PowerNodes colours: electricity #78A6B6, heat #9D0505, gas #49A078,
hydrogen #9DC3C2 (13)

## Package
Chosen: Streamlit
Why: quickest route to a dashboard plus an editable table tab in the browser; one package covers
sliders, tabs, st.data_editor and interactive charts; least code to read and change.
Alternatives considered: Plotly Dash (more control, more code, extra package for the grid),
Shiny for Python (reactive, fewer examples).

## Build steps
- [x] 1 skeleton  - [x] 2 numbers  - [x] 3 plots  - [x] 4 inputs
- [x] 5 errors    - [x] 6 saving   - [x] 7 polish
Steps 3 to 7 were built in one go at the student's request.

Start the GUI: `.venv\Scripts\python.exe -m streamlit run my_gui/app.py`
Files:
- my_gui/app.py: the page (sidebar inputs, Dashboard tab, Table tab).
- my_gui/model_link.py: scenario data <-> model; which inputs are sliders; the input table;
  JSON save/open; the time axis. Tested in tests/test_my_gui.py.
- my_gui/requirements.txt: streamlit>=1.40.
- .streamlit/config.toml: app only on this computer, no usage statistics, PowerNodes colour.

What was built and checked in the browser:
- Dashboard numbers match run.py (example: 64.1 % local electricity, 1,478 k€/yr).
- Solar slider to 6,000 kWp: 70.4 % local, 2,041 MWh import, 4,053 MWh export, 1,455 k€/yr,
  identical to running the model directly with kwp = 6,000.
- Editing kwp in the table moves the slider too; Reset brings back the example village.
- Heat pump COP = 0 shows "heat pump: cop = 0.0 is not allowed (must be > 0.0)" and hides
  the results until it is fixed.
- Open a scenario file: covered by tests (round trip, bad files), not yet clicked through.

## Open points
- Empty table cells show "None" (Streamlit's display of an empty value).
- The heat NLS is flat at zero: the heat pump and boiler cover all heat before the grid. That
  is the model, not a GUI bug.

## Wishes for the model (later)
Nothing for now (9: default)

## Phase 7: look back
(open)
