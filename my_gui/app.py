"""PowerNodes Lite dashboard. Start it from the project folder with:

    .venv\\Scripts\\python.exe -m streamlit run my_gui/app.py

How Streamlit works, in short: it runs this script from top to bottom every time something
changes in the page. Values that must survive between runs (the scenario being edited) live
in ``st.session_state``. The model runs once per distinct scenario; ``st.cache_data``
remembers the results, so moving a slider back is instant.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Streamlit only puts this file's own folder (my_gui) on Python's search path; add the
# project folder too, so `powernodes_lite` and `scenario` can be imported.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from my_gui.model_link import (apply_table_edits, example_scenario, hour_dates,  # noqa: E402
                               inputs_table, label, mwh_per_hour, other_inputs,
                               run_scenario, scenario_from_json, scenario_to_json, set_value,
                               size_inputs, slider_max)
from powernodes_lite.report import CARRIER_COLORS  # noqa: E402

st.set_page_config(page_title="PowerNodes Lite", page_icon="⚡", layout="wide")


def color(carrier: str) -> str:
    """The PowerNodes colour of a carrier (grey for a carrier without one)."""
    return CARRIER_COLORS.get(carrier, "#555555")


# =========================================================================================
# The scenario being edited, kept between runs of this script
# =========================================================================================
def load(data: dict) -> None:
    """Make ``data`` the scenario being edited (at the start, on Open and on Reset)."""
    st.session_state.scenario = data
    st.session_state.base = data      # the slider ranges are based on these values
    refresh_table()


def refresh_table() -> None:
    """Start the input table afresh, so it shows the current scenario."""
    st.session_state.table_version = st.session_state.get("table_version", 0) + 1


if "scenario" not in st.session_state:
    load(example_scenario())


def on_input(index: int, field: str, key: str) -> None:
    """A slider or number field changed: copy its value into the scenario."""
    st.session_state.scenario = set_value(st.session_state.scenario, index, field,
                                          st.session_state[key])
    refresh_table()


def on_table(key: str) -> None:
    """Cells of the input table changed: copy them into the scenario."""
    edits = st.session_state[key]["edited_rows"]
    st.session_state.scenario = apply_table_edits(st.session_state.scenario, edits)
    refresh_table()


def on_open(key: str) -> None:
    """A scenario file was chosen: check it, then load it."""
    file = st.session_state[key]
    if file is None:
        return
    try:
        load(scenario_from_json(file.getvalue().decode("utf-8")))
        st.session_state.message = ("success", f"Opened {file.name}.")
    except (ValueError, UnicodeDecodeError) as err:
        st.session_state.message = ("error", f"Could not open {file.name}: {err}")
    st.session_state.upload_version = st.session_state.get("upload_version", 0) + 1


def on_reset() -> None:
    load(example_scenario())
    st.session_state.message = ("success", "Back to the example village.")


scenario = st.session_state.scenario


# =========================================================================================
# Sidebar: sizes, advanced settings, save and open
# =========================================================================================
with st.sidebar:
    st.header("Sizes")
    for s in size_inputs(scenario):
        i, field = s["index"], s["field"]
        key = f"size_{i}_{field}"
        value = float(scenario["nodes"][i]["params"][field])
        base = float(st.session_state.base["nodes"][i]["params"][field])
        top = max(slider_max(base), value)
        st.session_state[key] = value          # show the scenario's current value
        st.slider(f"{s['node']}: {label(field, s['unit'])}", min_value=0.0, max_value=top,
                  step=top / 200, format="%.0f", key=key,
                  on_change=on_input, args=(i, field, key))

    with st.expander("Advanced settings"):
        st.session_state.adv_wacc = float(scenario.get("wacc", 0.04))
        st.number_input("WACC [0-1]", key="adv_wacc", format="%g", step=0.005,
                        on_change=on_input, args=(None, "wacc", "adv_wacc"),
                        help="Discount rate used to turn CAPEX into a yearly cost.")
        current_node = None
        for s in other_inputs(scenario):
            i, field = s["index"], s["field"]
            if s["node"] != current_node:
                current_node = s["node"]
                st.markdown(f"**{current_node}**")
            key = f"adv_{i}_{field}"
            value = scenario["nodes"][i]["params"].get(field)
            st.session_state[key] = None if value is None else float(value)
            st.number_input(label(field, s["unit"]), key=key, format="%g",
                            placeholder="no limit" if s["optional"] else None,
                            on_change=on_input, args=(i, field, key))

    st.header("Scenario file")
    st.download_button("Save scenario", scenario_to_json(scenario),
                       file_name="scenario.json", mime="application/json",
                       width="stretch")
    upload_key = f"upload_{st.session_state.get('upload_version', 0)}"
    st.file_uploader("Open a scenario", type="json", key=upload_key,
                     on_change=on_open, args=(upload_key,))
    st.button("Reset to the example village", on_click=on_reset, width="stretch")
    if "message" in st.session_state:
        kind, text = st.session_state.pop("message")
        (st.success if kind == "success" else st.error)(text)


# =========================================================================================
# Run the model
# =========================================================================================
@st.cache_data(max_entries=32)
def results_for(scenario_json: str):
    """Run the model once per distinct scenario; Streamlit remembers the answer."""
    return run_scenario(json.loads(scenario_json))


st.title("PowerNodes Lite")
st.caption("How do the sizes of PV, wind and battery change the local share and the import? "
           "Move a slider on the left: the model reruns the whole year at once.")

try:
    res = results_for(json.dumps(scenario))
    error = None
except ValueError as err:          # impossible input, named by the model itself
    res, error = None, str(err)
    st.error(f"**The model cannot run this scenario.** {error}  \n"
             "Change that input to continue; the results below are hidden until then.")

tab_dashboard, tab_table = st.tabs(["Dashboard", "Table"])


# =========================================================================================
# Dashboard tab: key numbers and three plots
# =========================================================================================
with tab_dashboard:
    if res is not None:
        balance = res.balance()      # one row per carrier, yearly totals in MWh
        kpis = res.kpis()            # headline numbers, such as the total annual cost
        dates = hour_dates()

        st.metric("Total annual cost [k€/yr]", f"{kpis['total annual cost [kEUR/yr]']:,.0f}",
                  help="Annuity of all investments plus the energy bill of the grids.")
        # One row of cards per carrier: how local it is, and what the grid has to do.
        for carrier in res.carriers:
            row = balance.loc[carrier]
            st.markdown(f"<h4 style='color:{color(carrier)};margin-bottom:0'>"
                        f"{carrier.capitalize()}</h4>", unsafe_allow_html=True)
            c1, c2, c3, c4 = st.columns(4)
            share = row["local share [%]"]
            c1.metric("Local share [%]", "–" if share != share else f"{share:.1f}")  # NaN
            c2.metric("Import [MWh]", f"{row['import [MWh]']:,.0f}")
            c3.metric("Export [MWh]", f"{row['export [MWh]']:,.0f}")
            c4.metric("Peak import [kW]", f"{row['peak import [kW]']:,.0f}",
                      help="The largest hourly import: what the grid connection must carry.")
            unserved, dumped = row["unserved [MWh]"], row["dumped [MWh]"]
            if unserved > 0 or dumped > 0:
                st.error(f"{carrier}: {unserved:,.1f} MWh unserved demand, "
                         f"{dumped:,.1f} MWh dumped surplus.")

        st.divider()
        st.subheader("Net Load Signal over the year")
        st.caption("Before the grid. Below zero: a deficit the grid must import; "
                   "above zero: a surplus it must export. In MWh per hour (= MW).")
        for carrier in res.carriers:
            nls = pd.DataFrame({carrier: mwh_per_hour(res.nls(carrier))}, index=dates)
            st.line_chart(nls, color=color(carrier), height=180, x_label="",
                          y_label=f"{carrier} [MWh/h]")

        st.subheader("Load duration curve")
        st.caption("The same Net Load Signal, sorted from the largest surplus to the "
                   "largest deficit. Where a curve crosses zero: hours with a surplus.")
        ldc = pd.DataFrame({c: mwh_per_hour(res.ldc(c)) for c in res.carriers},
                           index=pd.RangeIndex(1, len(dates) + 1, name="hours"))
        st.line_chart(ldc, color=[color(c) for c in res.carriers], height=300,
                      x_label="hours of the year, sorted", y_label="NLS [MWh/h]")

        st.subheader("Battery state of charge")
        levels = res.storage_levels()
        if levels:
            soc = pd.DataFrame({name: mwh_per_hour(v) for name, v in levels.items()},
                               index=dates)
            st.line_chart(soc, height=220, x_label="", y_label="stored energy [MWh]",
                          color=[color("electricity")] if len(levels) == 1 else None)
        else:
            st.info("This scenario has no battery.")


# =========================================================================================
# Table tab: all inputs (editable, like a spreadsheet) and the full result tables
# =========================================================================================
with tab_table:
    st.subheader("Inputs")
    st.caption("Double-click a cell to change it, press Enter to confirm. **None**: that node "
               "has no such input (or, for max_kw, no limit). The order of the rows is the "
               "merit order. Units: kWh/yr, kWp, kW, kWh; prices in EUR/kWh.")
    table = inputs_table(scenario)
    table_key = f"table_{st.session_state.table_version}"
    st.data_editor(table, key=table_key, on_change=on_table, args=(table_key,),
                   disabled=[c for c in ("node", "type", "carrier", "profile")
                             if c in table.columns],
                   width="stretch")

    if res is not None:
        st.subheader("Energy balance per carrier")
        st.caption("production + import + unserved = consumption + export + dumped")
        # Unserved demand and dumped surplus in red when they are not zero.
        st.dataframe(
            balance.style.format("{:,.1f}").map(
                lambda v: "color: red; font-weight: bold" if v > 0 else "",
                subset=["unserved [MWh]", "dumped [MWh]"]),
            width="stretch")
        st.subheader("Costs per node")
        st.dataframe(res.economics().style.format(
            {"size": "{:,.0f}", "capex [kEUR]": "{:,.1f}", "annual cost [kEUR/yr]": "{:,.1f}"}),
            width="stretch")
