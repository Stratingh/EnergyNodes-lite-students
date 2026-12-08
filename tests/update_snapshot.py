"""Rewrite tests/snapshot_kpis.json and print what changed. Use ONLY for intended changes.

    python tests/update_snapshot.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from powernodes_lite import run  # noqa: E402
from scenario import SCENARIO  # noqa: E402

SNAPSHOT = Path(__file__).with_name("snapshot_kpis.json")

if __name__ == "__main__":
    new = run(SCENARIO).kpis()
    old = json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else {}
    for key in sorted(set(old) | set(new)):
        a, b = old.get(key), new.get(key)
        if a is None or b is None or abs(a - b) > 1e-6 * max(1.0, abs(a)):
            print(f"{key:45s} {a!s:>15} -> {b!s:>15}")
    SNAPSHOT.write_text(json.dumps(new, indent=2))
    print(f"written {SNAPSHOT}")
