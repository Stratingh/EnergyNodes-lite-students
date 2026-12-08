"""Results integrity: the example village must give the same KPIs as last time.

If this test fails, the model now computes different numbers. That may be intended
(a bug fix, a new feature) or not (a silent change). Find out which before going on.
Only when the change is intended: run `python tests/update_snapshot.py` and explain the
differences it prints.
"""
import json
from pathlib import Path

import pytest

from powernodes_lite import run
from scenario import SCENARIO

SNAPSHOT = Path(__file__).with_name("snapshot_kpis.json")


def test_example_village_kpis_unchanged():
    expected = json.loads(SNAPSHOT.read_text())
    actual = run(SCENARIO).kpis()
    assert sorted(actual) == sorted(expected), "the set of KPIs changed"
    for key, value in expected.items():
        assert actual[key] == pytest.approx(value, rel=1e-6, abs=1e-6), key
