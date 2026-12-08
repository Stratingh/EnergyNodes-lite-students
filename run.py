"""Run the example village and write the results to output/.

    python run.py
"""
import time

from powernodes_lite import run, write_report
from scenario import SCENARIO

if __name__ == "__main__":
    t0 = time.perf_counter()
    results = run(SCENARIO)
    print(results.summary())
    path = write_report(results, "output", title="PowerNodes Lite - example village")
    print(f"\nReport: {path.resolve()}  ({time.perf_counter() - t0:.1f} s)")
