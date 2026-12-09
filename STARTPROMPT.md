# Start prompt

Open an empty folder (or this repository) in Claude Code, then copy the prompt below into the
chat. You do not need to install anything yourself: the assistant gets the code, sets up Python
and the packages inside the project folder, runs the model and shows you the result. After that
it helps you design and build your own GUI.

```text
Set up PowerNodes Lite for me, run it, and then help me build my own GUI.
If this folder does not contain the project yet, first clone
https://github.com/Stratingh/EnergyNodes-lite-students and work inside it.
Then read START_HERE.md and follow it step by step.
I am new to Python and the terminal: explain each command in one sentence before you run it,
and ask me before installing anything outside the project folder.
```

What happens:

1. **Setup** (`START_HERE.md`): the assistant finds or installs Python (with your OK), runs
   `setup_env.py`, which puts everything the project needs in the folder `.venv`, and runs the
   tests and the example village. The first time this takes a few minutes.
2. **First result**: the report of the example village opens in your browser, and the assistant
   explains the key numbers. It offers one small experiment in the terminal.
3. **Your GUI** (`BUILD_YOUR_GUI.md`): questions about what your GUI should show and how it should
   look, a choice of Python package, then building it with you step by step.

**Continuing later?** Start a new session in the project folder and use:

```text
Read START_HERE.md, BUILD_YOUR_GUI.md and GUI_PLAN.md. The project is already set up
(if .venv is missing, run setup_env.py first). We were working on my GUI; continue at the
first open question or unchecked build step in GUI_PLAN.md. First tell me in three lines
where we are.
```

Tips:

- Answer questions with letters ("1a, 2 see below, 3c") or "defaults". Change your mind at any time.
- Ask "why?" whenever the assistant recommends something. It should explain in terms you can
  judge: what the user sees, how much work it is, how hard it is to change later.
- After each build step, try the GUI yourself before saying "next".
- Without an assistant: `python setup_env.py` (Windows: `py setup_env.py`) does the setup and
  the first run on its own.
