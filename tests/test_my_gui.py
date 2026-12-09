"""Tests for the GUI's helper functions (my_gui/model_link.py)."""
import pytest

from my_gui.model_link import (apply_table_edits, example_scenario, hour_dates, inputs_table,
                               other_inputs, run_scenario, scenario_from_json,
                               scenario_to_json, set_value, size_inputs, slider_max)
from powernodes_lite import run
from scenario import SCENARIO


def _index(data, name):
    return next(i for i, n in enumerate(data["nodes"]) if n["name"] == name)


def test_gui_gives_the_same_numbers_as_run_py():
    """The GUI's route (scenario as data -> fresh nodes -> run) changes no result."""
    via_gui = run_scenario(example_scenario()).kpis()
    direct = run(SCENARIO).kpis()
    assert via_gui == pytest.approx(direct)


def test_running_twice_gives_the_same_numbers():
    """Fresh nodes per run: nothing (such as a battery's charge) carries over."""
    data = example_scenario()
    assert run_scenario(data).kpis() == pytest.approx(run_scenario(data).kpis())


def test_sliders_are_the_sizes_of_sources_converters_and_storage():
    sliders = {(s["node"], s["field"]) for s in size_inputs(example_scenario())}
    assert sliders == {("solar roofs", "kwp"), ("wind turbine", "kw"),
                       ("heat pump", "kw_heat"), ("gas boiler", "kw_heat"),
                       ("battery", "kwh"), ("battery", "kw")}


def test_every_number_input_is_a_slider_or_an_advanced_setting():
    data = example_scenario()
    shown = {(s["index"], s["field"]) for s in size_inputs(data) + other_inputs(data)}
    expected = {(i, field) for i, node in enumerate(data["nodes"])
                for field, value in node["params"].items()
                if field not in ("carrier", "profile")}
    assert shown == expected


def test_slider_max_is_round_and_above_the_value():
    assert slider_max(3_000) == 20_000
    assert slider_max(1_000) == 4_000
    assert slider_max(0) == 100
    for v in (1, 37, 999, 4_000, 123_456):
        assert slider_max(v) >= 4 * v


def test_bigger_solar_roofs_give_more_export():
    """A size change in the data reaches the model (no recomputing in the GUI)."""
    data = example_scenario()
    bigger = set_value(data, _index(data, "solar roofs"), "kwp", 6_000.0)
    assert data["nodes"][_index(data, "solar roofs")]["params"]["kwp"] == 3_000  # copy
    before = run_scenario(data).balance().loc["electricity", "export [MWh]"]
    after = run_scenario(bigger).balance().loc["electricity", "export [MWh]"]
    assert after > before


def test_table_without_edits_changes_nothing():
    data = example_scenario()
    table = inputs_table(data)
    assert list(table["node"]) == [n["name"] for n in data["nodes"]]
    assert apply_table_edits(data, {}) == data


def test_table_edits_reach_the_scenario():
    data = example_scenario()
    pv, grid = _index(data, "solar roofs"), _index(data, "electricity grid")
    edited = apply_table_edits(data, {
        pv: {"kwp": 5_000, "cop": 9.0},          # cop: the PV node has none -> ignored
        grid: {"max_kw": 800.0},
    })
    assert edited["nodes"][pv]["params"]["kwp"] == 5_000
    assert "cop" not in edited["nodes"][pv]["params"]
    assert edited["nodes"][grid]["params"]["max_kw"] == 800.0
    cleared = apply_table_edits(edited, {grid: {"max_kw": None}, pv: {"kwp": None}})
    assert cleared["nodes"][grid]["params"]["max_kw"] is None   # optional: cleared
    assert cleared["nodes"][pv]["params"]["kwp"] == 5_000       # required: kept


def test_impossible_input_names_the_node_and_the_field():
    data = example_scenario()
    bad = set_value(data, _index(data, "heat pump"), "cop", 0.0)
    with pytest.raises(ValueError, match="heat pump: cop"):
        run_scenario(bad)


def test_save_and_open_give_the_same_scenario():
    data = example_scenario()
    assert scenario_from_json(scenario_to_json(data)) == data


@pytest.mark.parametrize("text, message", [
    ("not json", "not a valid JSON"),
    ('{"wacc": 0.04}', "no list of nodes"),
    ('{"nodes": [{"type": "Teleporter", "name": "x"}]}', "unknown type"),
])
def test_opening_a_bad_file_gives_a_clear_message(text, message):
    with pytest.raises(ValueError, match=message):
        scenario_from_json(text)


def test_time_axis_has_8760_hours_without_29_february():
    dates = hour_dates()
    assert len(dates) == 8760
    assert not ((dates.month == 2) & (dates.day == 29)).any()
    assert str(dates[0]) == "2024-01-01 00:00:00"
    assert str(dates[-1]) == "2024-12-31 23:00:00"
