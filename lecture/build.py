"""Build lecture/index.html from template.html with numbers from a fresh model run.

    python lecture/build.py

Run it again after a change to the model, so the charts in the slides show current results.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from powernodes_lite import ELECTRICITY, run  # noqa: E402
from scenario import SCENARIO  # noqa: E402

WEEK = slice(14 * 24, 21 * 24)  # 15-21 January
NODES = ["households electricity", "solar roofs", "wind turbine", "heat pump", "battery",
         "electricity grid"]


def r(values, digits=3):
    return [round(float(v), digits) for v in values]


if __name__ == "__main__":
    res = run(SCENARIO)
    week = {n: r(res.flows[(n, ELECTRICITY)][WEEK] / 1000) for n in NODES}
    hour = int(np.argmax(week["solar roofs"]))  # the sunniest hour of the week, for step 1
    data = {
        "week": week,
        "weeknls": r(res.nls(ELECTRICITY)[WEEK] / 1000),
        "ldc": r(res.ldc(ELECTRICITY)[::40] / 1000),
        "hour": hour,
        "hourOfYear": WEEK.start + hour,
        "bal": {c: {k: round(float(v), 1) for k, v in row.items()}
                for c, row in res.balance().T.to_dict().items()},
    }
    html = (HERE / "template.html").read_text(encoding="utf-8")
    (HERE / "index.html").write_text(html.replace("/*DATA*/", json.dumps(data)), encoding="utf-8")
    print(f"written {HERE / 'index.html'}")
