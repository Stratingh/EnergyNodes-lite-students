"""Set up PowerNodes Lite and run it once, with one command:

    python setup_env.py            (Windows: py setup_env.py also works)

What it does, in order:
1. checks that this Python is version 3.10 or newer;
2. creates a private Python environment in the folder .venv (once), so nothing is installed
   for the rest of your computer;
3. installs the packages from requirements.txt into it (and my_gui/requirements.txt, if your
   own GUI has one);
4. runs the tests, then the example village, and says where the report is.

It only uses Python's standard library, so it runs before anything is installed. Running it
again is safe: it reuses the environment and only installs what is missing.
"""
from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
MIN_PYTHON = (3, 10)


def venv_python() -> Path:
    """The Python inside .venv: Scripts\\python.exe on Windows, bin/python elsewhere."""
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def step(text: str) -> None:
    print(f"\n=== {text}", flush=True)


def fail(text: str) -> None:
    print(f"\nSETUP STOPPED: {text}", flush=True)
    sys.exit(1)


def run(args: list, what: str) -> None:
    """Run a command in the project folder; stop with a readable message if it fails."""
    result = subprocess.run([str(a) for a in args], cwd=ROOT)
    if result.returncode != 0:
        fail(f"{what} failed (exit code {result.returncode}). The lines above say why.")


def main() -> None:
    step("1/4  Python version")
    version = ".".join(map(str, sys.version_info[:3]))
    print(f"Python {version} at {sys.executable}")
    if sys.version_info[:2] < MIN_PYTHON:
        fail(f"PowerNodes Lite needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer; "
             f"this is {version}. Install a newer Python and run this script with it.")

    step("2/4  Project environment (.venv)")
    py = venv_python()
    if py.exists():
        print(f"Using the existing environment: {VENV}")
    else:
        print(f"Creating {VENV} (once, takes a few seconds)")
        try:
            venv.create(VENV, with_pip=True)
        except Exception as err:  # e.g. Debian/Ubuntu without the python3-venv package
            fail(f"could not create the environment: {err}")
    if not py.exists():
        fail(f"the environment has no Python at {py}. Delete the .venv folder and try again.")

    step("3/4  Packages (needs internet the first time)")
    print("The first time this downloads about 100 MB and can take a few minutes.\n"
          "Lines from pip scrolling by are normal; do not stop it.")
    requirements = [ROOT / "requirements.txt"]
    if (ROOT / "my_gui" / "requirements.txt").exists():
        requirements.append(ROOT / "my_gui" / "requirements.txt")
    for req in requirements:
        print(f"Installing {req.relative_to(ROOT)}")
        run([py, "-m", "pip", "install", "--disable-pip-version-check", "-r", req],
            f"installing {req.name} (no internet, or a proxy blocking pip?)")

    step("4/4  Tests and the example village")
    run([py, "-m", "pytest", "-q"], "the tests")
    run([py, "run.py"], "running the example village")

    report = ROOT / "output" / "report.html"
    rel = os.path.relpath(py, ROOT)
    print(f"""
SETUP DONE
- Report of the example village: {report}
- From now on, run the project with the Python of the environment:
      {rel} run.py
      {rel} -m pytest -q
""")


if __name__ == "__main__":
    main()
