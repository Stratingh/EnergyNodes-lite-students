"""Scenarios as data: saving and reading back, and the library of node types."""
import json

import pytest

from powernodes_lite import ELECTRICITY, Node, run
from powernodes_lite.nodes import NODE_TYPES
from powernodes_lite.scenario_io import (library, results_to_dict, scenario_from_dict,
                                         scenario_to_dict)
from scenario import SCENARIO


def test_scenario_round_trip_gives_identical_results():
    """Saving to data and reading back must not change a single number."""
    data = json.loads(json.dumps(scenario_to_dict(SCENARIO)))
    nodes, wacc = scenario_from_dict(data)
    assert run(nodes, wacc).kpis() == run(SCENARIO).kpis()


def test_library_has_every_node_type_with_its_fields():
    lib = library(SCENARIO)
    assert {t["type"] for t in lib["types"]} == set(NODE_TYPES)
    pv = next(t for t in lib["types"] if t["type"] == "SolarPV")
    fields = {f["name"]: f for f in pv["fields"]}
    example_pv = next(n for n in SCENARIO if type(n).__name__ == "SolarPV")
    assert fields["kwp"]["default"] == example_pv.kwp   # from the example, not 0
    assert fields["capex_per_unit"]["group"] == "economic"


def test_a_new_node_class_appears_in_the_library_by_itself():
    class Flywheel(Node):
        category = "storage"
        carriers = (ELECTRICITY,)

        def __init__(self, name, kwh: float = 10.0, **economics):
            super().__init__(name, **economics)
            self.kwh = kwh

        def step(self, h, nls):
            return {ELECTRICITY: 0.0}

    try:
        fw = next(t for t in library()["types"] if t["type"] == "Flywheel")
        assert [f["name"] for f in fw["fields"]][:1] == ["kwh"]
    finally:
        NODE_TYPES.pop("Flywheel")


@pytest.mark.parametrize("change, message", [
    (lambda d: d["nodes"][4]["params"].update(cop=0), "heat pump: cop"),
    (lambda d: d["nodes"][0].update(type="Teleporter"), "unknown type"),
    (lambda d: d["nodes"][2]["params"].update(colour="blue"), "unknown field"),
    (lambda d: d["nodes"][2].update(name=" "), "name is empty"),
])
def test_bad_input_gives_a_message_naming_the_problem(change, message):
    data = scenario_to_dict(SCENARIO)
    change(data)
    with pytest.raises(ValueError, match=message):
        scenario_from_dict(data)


def test_results_as_data_are_valid_json():
    """NaN (e.g. a share of zero consumption) must not leak into JSON."""
    out = results_to_dict(run(SCENARIO))
    json.dumps(out, allow_nan=False)   # raises if a NaN slipped through
    assert len(out["nls"]["electricity"]) == 8760 and "battery" in out["storage"]
