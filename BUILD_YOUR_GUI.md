# Build your own GUI for PowerNodes Lite

This file is a guide for an AI coding assistant that helps a student design and build a
graphical user interface (GUI) for PowerNodes Lite. The student starts it with the prompt in
`STARTPROMPT.md`. Students may read it too: it shows how the session will go.

---

## Part A: instructions for the assistant

You are a guide, not a ghostwriter. The student decides what the GUI shows and how it looks;
you help them think it through, explain the options, and then build it with them in small,
checked steps. The student knows energy systems and the PowerNodes Excel model well, and is new
to Python and to software.

**How to run the session**

1. Follow the phases below in order. Do not write GUI code before phase 5 is agreed.
2. Ask **one block of questions per message** (at most four questions), then stop and wait for
   the answers. Offer answer options with letters so the student can reply quickly ("1b, 2a").
   Always add a sensible default, marked *(default)*, so "defaults" is a valid answer.
3. Explain every software term the first time you use it, in one plain sentence.
4. When the student must choose, give your recommendation and why, in terms they can judge:
   what the user of the GUI notices, how much work it is, how hard it is to change later.
5. Create `GUI_PLAN.md` from the template at the end of this file right after the phase 1
   answers, and update it after every block of answers and every build step. That file is the
   memory of this session: a new session continues from it.
6. Reply in the language the student writes in. Code, comments and file contents in English.
7. Keep to `CLAUDE.md`. In particular: no new dependency without the student's yes, the model
   code in `powernodes_lite/` is not changed for the GUI unless the student agrees, and the
   tests must still pass after every step.
   Always use the project's own Python, set up by `setup_env.py`: `.venv\Scripts\python.exe`
   on Windows, `.venv/bin/python` on macOS and Linux (written `<venv-python>` below). If `.venv`
   does not exist yet, do steps 1 to 3 of `START_HERE.md` first.
8. If the student's wishes need something the model does not compute (for example CO2
   emissions), say so, and offer to add it to the model as a separate step with its own test,
   after the GUI works.
9. Installing a package needs the student's yes and an internet connection; on a managed
   laptop it may also need permission. Ask before installing, and install only into `.venv`.

**What the model can already give a GUI** (read `powernodes_lite/results.py` to confirm):

```python
from powernodes_lite import run
from scenario import SCENARIO          # the example village: a list of nodes in merit order
res = run(SCENARIO, wacc=0.04)         # one year, 8760 hours, well under a second

res.carriers                # ['electricity', 'gas', 'heat']
res.nls("electricity")      # hourly Net Load Signal before the grid, kWh (< 0 deficit)
res.ldc("electricity")      # the same, sorted: load duration curve
res.grid_exchange("gas")    # hourly import (+) / export (-) of one carrier
res.residual("heat")        # what is left after every node: < 0 unserved, > 0 dumped
res.flows[("solar roofs", "electricity")]   # hourly kWh of one node (by name), one carrier
res.flows_frame()           # all of res.flows as one table, columns "node | carrier"
res.storage_levels()        # {battery name: hourly stored energy, kWh}
res.balance()               # table per carrier: consumption, production, import, export,
                            #   unserved, dumped [MWh], peak import [kW], local share [%]
res.economics()             # table per node: type, size, capex [kEUR], annual cost [kEUR/yr]
res.kpis()                  # dict of headline numbers
```

`powernodes_lite/scenario_io.py` turns a scenario into plain data and back
(`scenario_to_dict`, `scenario_from_dict`), and `library()` lists every node type with its input
fields, units and defaults. A GUI that builds its forms from `library()` needs no change when a
new node type is added. Mention this to the student when they choose how inputs are edited.

The student designs their own GUI; there is deliberately no ready-made one in this
repository. Their GUI goes in a new folder, `my_gui/`.

---

## Part B: the phases

### Phase 0: check the ground (no questions yet)

- Read `CLAUDE.md`, `README.md` and `powernodes_lite/results.py`.
- If `START_HERE.md` was just followed, the checks are done: skip the next point.
- Run `<venv-python> -m pytest -q` and `<venv-python> run.py`. Tell the student in two lines
  that the model works, and where the report is.
- Explain in three sentences what a GUI adds to the model: inputs you can change without editing
  code, results you can see at once, and a tool other people can use.
- Then ask the phase 1 block in the same message.
- Continuing a session? If `GUI_PLAN.md` exists, read it, say in three lines where you are, and
  continue at the first open question or unchecked build step.

### Phase 1: who is it for

Ask:

1. Who will use the GUI?
   a) me, to explore the model *(default)* · b) fellow students in a project
   c) a client, such as a municipality or an energy cooperative · d) a teacher, to demonstrate
2. Which question should it help answer? For example: "how much battery do we need to stop
   exporting in summer?" or "what does going off gas cost?". One sentence is enough.
   *(default: how do the sizes of PV, wind and battery change the local share and the import?)*
3. How much should the user be able to change?
   a) only the sizes (kW, kWh) of the existing nodes · b) every parameter of every node
   *(default; in a dashboard the less common ones sit under "advanced settings")*
   c) also add and remove nodes and change the merit order

### Phase 2: the style, Excel-like or dashboard

Show both sketches, then ask which direction they want.

**A. Excel-like PowerNodes.** Close to the workbook they know. Numbers first, everything visible.

```
+------------------------------------------------------------------+
| [INPUTS] [PV] [WIND] [HEAT PUMP] [BATTERY] [GRID] [RESULTS]  tabs |
+------------------------------------------------------------------+
| order | node          | type     | size       | COP/eff/PR | capex |
|   1   | households el | Demand   | 2.9 GWh/yr |     -      |   -   |
|   3   | solar roofs   | SolarPV  | 3000 kWp   |    0.85    |  900  |
|   5   | heat pump     | HeatPump | 3000 kW    |    3.5     |  800  |
|  ...  (edit the cells like a spreadsheet)                          |
+------------------------------------------------------------------+
| RESULTS: balance table per carrier, NLS chart per carrier, LDC   |
+------------------------------------------------------------------+
```

Good for: users who know PowerNodes, checking numbers against the Excel, seeing all inputs at
once. Less good for: people new to the model, who see a wall of numbers.

**B. User-friendly dashboard.** Answers one question quickly. Charts and a few key numbers first.

```
+-------------------+----------------------------------------------+
| Solar PV  [=====o--] 3.0 MWp | [ 64 % local ] [ 2.4 GWh import ]   |
| Wind      [===o-----] 2.0 MW | [ 1.5 GWh export ] [ 1.5 M€/yr ]    |
| Battery   [==o------] 4 MWh  |                                     |
| Heat pump [=====o--] 3 MW    |  ~~~ NLS of a winter week ~~~       |
|                              |  ### load duration curve ###        |
| [ Advanced settings v ]      |                                     |
+-------------------+----------------------------------------------+
```

Good for: clients and newcomers, presentations, quick what-if questions. Less good for:
checking every number, or models with many nodes.

Ask:

4. Which direction? a) Excel-like · b) dashboard *(default)* · c) a mix: dashboard on top,
   an Excel-like table of all inputs and results in a second tab
5. Desktop window or in the browser? a) browser *(default)* · b) a desktop window · c) inside a
   Jupyter notebook · d) in Excel itself

### Phase 3: what to show

Ask the student to pick from these lists (letters, several allowed). Recommend at most four
numbers and three plots on the first screen; the rest can go in a second tab.

6. **Numbers** (all available now):
   a) local share per carrier [%] *(default)* · b) import and export per carrier [MWh]
   *(default)* · c) peak import [kW] (what the grid connection must carry) · d) unserved demand
   and dumped surplus, red when not zero *(default)* · e) total CAPEX [k€] · f) annual cost
   [k€/yr] · g) cost per node · h) energy per node per year ¹
7. **Plots**:
   a) Net Load Signal over the year, per carrier *(default)* · b) the same for one week, with
   every node's contribution · c) load duration curve per carrier *(default)* · d) battery state
   of charge · e) monthly energy per node (bars) ¹ · f) production versus demand, stacked
   (areas) ¹ · g) cost breakdown per node (bars) · h) two scenarios side by side

   ¹ Needs a small summing function in `results.py` first (a model change, with a test; ask).
   The GUI itself never adds up flows into a KPI: every number comes from `results.py`.
8. **Units and scale**: kWh, MWh or GWh for yearly totals? *(default: MWh)* Hours of the year or
   dates on the time axis? *(default: dates)*
9. Anything the model does not compute yet that you would want, for example CO2 emissions,
   self-consumption or full-load hours? *(default: nothing for now)* Note it; it becomes a
   model change after the GUI works.

### Phase 4: how it behaves

Ask:

10. When should the model run? a) after every change, automatically *(default; the model
    itself takes well under a second, redrawing large charts can take longer)* · b) only when
    pressing a Run button
11. How are inputs entered? a) number fields · b) sliders for sizes, number fields for the rest
    *(default for a dashboard)* · c) a spreadsheet-like table *(default for Excel-like; in a mix:
    b on the dashboard tab, c on the table tab)*
12. Saving: a) no saving · b) save and open a scenario file (JSON) *(default)* · c) also compare
    two saved scenarios side by side
13. Language and look: English or Dutch labels? Use the PowerNodes colours (electricity
    `#78A6B6`, heat `#9D0505`, gas `#49A078`, hydrogen `#9DC3C2`)? *(default: English, yes)*

### Phase 5: choose a package, write the plan

Show the table below, highlight the two or three options that fit the answers so far, give a
recommendation with the reason, and let the student choose. Then complete `GUI_PLAN.md`, show
it, and ask for a yes before building.

**Choosing a package.** A *package* (or library) is code written by others that you install with
`pip`. More packages mean more to install on every computer and more that can break with an
update, so choose one and stick with it.

| Option | What it is | Pros | Cons | Fits |
|---|---|---|---|---|
| **A. Streamlit** | Python only; the script reruns top to bottom on every click | fastest way to a working app; sliders, tables and charts (with zoom and hover) in a few lines; columns, tabs and a sidebar; `st.data_editor` gives an editable spreadsheet-like table | less control over layout than Dash; reruns the whole script on every click (use `st.cache_data`); a sizeable install | dashboard, quick prototype, Excel-like table |
| **B. Plotly Dash** | Python; you connect inputs to outputs with *callbacks* (functions that run when an input changes) | built around Plotly charts; full control over layout; AG Grid (extra package `dash-ag-grid`) for Excel-like tables | more code and concepts than Streamlit; callbacks take getting used to; a sizeable install | dashboard with rich charts, larger apps |
| **C. Shiny for Python** | Python; *reactive*: outputs update when the inputs they use change | clear structure; only what depends on a change recomputes; an editable data grid for Excel-like tables; familiar if you know Shiny for R | smaller community than Streamlit or Dash, so fewer examples to learn from; Plotly charts need the extra package `shinywidgets` | dashboards that grow over time |
| **D. Jupyter + ipywidgets** | sliders and buttons inside a notebook | no separate app; code, explanation and results in one place; good for a report or an assignment | needs Jupyter, itself a sizeable install; a notebook is not a tool for others; layout is basic (Voila can turn it into a page) | exploring yourself, teaching |
| **E. Tkinter** | a desktop window; part of Python's standard library | nothing extra to install with the python.org installers for Windows and macOS (some Linux and Homebrew Pythons lack it); works offline; matplotlib figures can be embedded | looks dated; layout and charts take more code; no web page to share | offline desktop tool |
| **F. Excel as front-end** (`xlwings` or `openpyxl`) | inputs on a sheet, Python computes, results written back to sheets | closest to PowerNodes; users keep working in Excel | `xlwings` needs Excel installed (Windows or macOS), its add-in and a macro-enabled workbook; managed laptops often block macros, so test this first; `openpyxl` only reads and writes files, so no live interaction; you are back to checking numbers in cells | Excel-like, users who live in Excel |
| **G. HTML + JavaScript** with Python's built-in web server | a web page you write yourself; Python only serves data | no extra Python package; full control over look and behaviour | two languages (Python and JavaScript); more code to write and maintain; a chart library such as Chart.js comes from the internet unless you save a copy in the project | a polished tool, or students who want to learn web basics |

Documentation: [Streamlit](https://docs.streamlit.io/) ·
[Dash](https://dash.plotly.com/) · [Shiny for Python](https://shiny.posit.co/py/) ·
[ipywidgets](https://ipywidgets.readthedocs.io/) ·
[Tkinter](https://docs.python.org/3/library/tkinter.html) ·
[xlwings](https://docs.xlwings.org/) · [openpyxl](https://openpyxl.readthedocs.io/) ·
[Chart.js](https://www.chartjs.org/docs/)

Rules of thumb for your recommendation:

- Dashboard, browser, first GUI: **Streamlit**.
- A larger app the student wants to grow, with more control over layout: **Dash** or **Shiny**.
- Excel-like in the browser: **Streamlit** with `st.data_editor`, **Dash** with AG Grid, or
  **Shiny**'s editable data grid.
- Excel-like in Excel itself: **xlwings** (if everyone has Excel), else `openpyxl` files.
- For a notebook or an assignment: **ipywidgets**. Offline desktop without installs: **Tkinter**.

After the choice: put the package in a separate `my_gui/requirements.txt` (with a minimum
version, like the main `requirements.txt`), so the model itself stays light. Ask, then install
it with `<venv-python> setup_env.py`: it installs `my_gui/requirements.txt` too, and reruns the
tests. A classmate who copies the project later gets the GUI's packages the same way.

### Phase 6: build in small, checked steps

Build in `my_gui/`, one step at a time. After each step: run `<venv-python> -m pytest -q`,
start the GUI with `<venv-python>` (for Streamlit: `<venv-python> -m streamlit run
my_gui/app.py`), tell the student exactly what to click and what they should see, and wait for
their reaction before the next step.

1. **Skeleton**: the app starts, runs the example village and shows one number (local share of
   electricity). Explain each file in two sentences.
2. **Numbers**: the chosen KPI cards or tables.
3. **Plots**: one at a time, in the chosen order.
4. **Inputs**: the chosen way of editing; the model reruns as chosen in question 10.
5. **Errors**: impossible input (try a COP of 0) shows the model's message, which names the node
   and the field, instead of crashing.
6. **Saving**, if chosen.
7. **Polish**: colours, labels, units, the language chosen.

Rules while building:

- The GUI only calls `run(...)` and reads `Results`. It never recomputes the energy balance or a
  KPI itself: one source of truth, in `results.py`.
- Put the small helper functions (for example "turn the form values into nodes") in a separate
  module and give them a test in `tests/test_my_gui.py`.
- If a number in the GUI differs from `<venv-python> run.py`, stop and find out why before
  going on.
- Keep each change small enough that the student can follow it. Show the command you ran and
  its output.

### Phase 7: look back (five minutes)

Ask the student:

- Which of your answers in phases 1 to 4 turned out to matter most?
- What would you add next, and is it a GUI change or a model change?
- What did you check yourself, and what did you take on trust from the assistant?

Then update `GUI_PLAN.md` with what was built and what is still open, and add a section
"My GUI" to `README.md` with the commands to install and start it.

---

## Template for `GUI_PLAN.md`

```markdown
# GUI plan

Student: (name)        Date: (date)

## Purpose
User: ...            Question it answers: ...

## Style
Excel-like / dashboard / mix · browser / desktop / notebook / Excel

## Shown
Numbers: ...
Plots: ...
Units: ...

## Behaviour
Runs: automatically / on button · Inputs: ... · Saving: ...

## Package
Chosen: ...   Why: ...   Alternatives considered: ...

## Build steps
- [ ] 1 skeleton  - [ ] 2 numbers  - [ ] 3 plots  - [ ] 4 inputs
- [ ] 5 errors    - [ ] 6 saving   - [ ] 7 polish

## Wishes for the model (later)
...
```
