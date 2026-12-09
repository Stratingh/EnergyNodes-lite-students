# Start here: set up PowerNodes Lite and run it

This file is for an AI coding assistant that sets up PowerNodes Lite for a student, runs it,
and then hands over to `BUILD_YOUR_GUI.md`. The student starts it with the prompt in
`STARTPROMPT.md`. Students may read it too: it says what will happen on their computer.

## Rules for the assistant

- The student knows energy systems and the PowerNodes Excel model, and is new to Python and to
  the terminal. Before each command, say in one sentence what it does. Reply in the language
  the student writes in.
- Everything the project needs is installed inside the project folder, in `.venv` (a private
  Python environment). Never install packages into the computer's own Python.
- Ask before installing anything outside the project folder (such as Python itself), and before
  anything that needs administrator rights.
- After setup, always use the environment's Python for this project:
  `.venv\Scripts\python.exe` on Windows, `.venv/bin/python` on macOS and Linux. Below this is
  written as `<venv-python>`.
- If a step fails, show the relevant lines of the error, explain them plainly, and propose one
  fix. Do not try several fixes in a row without telling the student.

## Step 1: the code

If the current folder does not contain `setup_env.py`, the project is not here yet. Clone it
(`git clone https://github.com/Stratingh/EnergyNodes-lite-students`) and work inside the new
folder from then on. Then read `CLAUDE.md` in that folder now: it holds the project's rules, and
it is not loaded automatically when the session started in the parent folder. Tell the student
to open the project folder itself in later sessions. If `git` is missing, ask the student to download the repository as a ZIP
from GitHub and open the unpacked folder instead.

## Step 2: a Python of version 3.10 or newer

Find one, in this order, and use the first that reports 3.10 or newer. If several are installed
(on Windows `py -0` lists them), prefer 3.12 or 3.13: a very new Python may not have ready-made
packages for numpy, pandas or matplotlib yet.

- Windows: `py --version`, then `python --version`. On Windows, `python` may be a shortcut
  to the Microsoft Store that installs nothing: if it opens the Store or prints no version,
  treat it as missing.
- macOS and Linux: `python3 --version`, then `python --version`.

If there is none, ask the student before installing one:

- Windows: `winget install -e --id Python.Python.3.12`. Afterwards a new terminal may be needed
  before `py` works.
- macOS: the installer from <https://www.python.org/downloads/>, or `brew install python@3.12`
  if Homebrew is there.
- A managed laptop that blocks installing: the student asks the teacher or IT; stop here.

## Step 3: set up and run

Run `setup_env.py` with the Python from step 2, for example `py setup_env.py` (or
`py -3.12 setup_env.py` to pick a version). It creates
`.venv`, installs the packages from `requirements.txt`, runs the tests and the example village.
The first time it downloads packages, which takes a few minutes; say so before starting.
Later runs take seconds.

It ends with `SETUP DONE`, or with `SETUP STOPPED:` and the reason. Common causes: no internet
or a proxy blocking `pip`; a Python so new that pip tries to build numpy or pandas from source
(a long compiler error): run the script with an older Python, such as `py -3.12 setup_env.py`,
after deleting the `.venv` folder (ask first); on Linux the `venv` module missing (package
`python3-venv`).

## Step 4: show the result

- Open `output/report.html` in the browser (Windows `start output\report.html`, macOS
  `open output/report.html`, Linux `xdg-open output/report.html`).
- Explain in at most six lines what just happened: one year of 8760 hours with KNMI 2024
  weather; the nodes in `scenario.py` act in merit order on one balance per carrier, the Net
  Load Signal; and the key numbers from the output: local share of electricity, import and
  export, and that all heat is made locally, mostly by the heat pump; the gas import is what
  the gas boiler burns for the rest.
- Tell the student that from now on the model runs with `<venv-python> run.py`, and the checks
  with `<venv-python> -m pytest -q`.

## Step 5: one experiment in the terminal (offer it; skip if the student wants to move on)

1. Ask the student what they expect to happen to the local share and the export when the solar
   roofs are doubled. Then change `kwp=3_000` to `kwp=6_000` in `scenario.py`, run
   `<venv-python> run.py`, and compare with their expectation.
2. Run `<venv-python> -m pytest -q`. The snapshot test now fails: it guards the reference
   numbers of the example village, so a change in results is never silent. That is the check
   doing its job, not a bug.
3. Put the value back to `kwp=3_000` and run the tests again: all pass.

## Step 6: on to the GUI

Ask whether the student wants to build their own GUI now. If yes, read `BUILD_YOUR_GUI.md` and
follow it. Its phase 0 checks are already done here, so start with its short explanation of what
a GUI adds, and the phase 1 questions.
