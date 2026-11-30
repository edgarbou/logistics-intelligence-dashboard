"""Carrier Performance — mirrors Project.pbix Page 2."""
from __future__ import annotations

import plotly.express as px
import streamlit as st

from components.navigation import empty_guard, page_header
from components.tables import metric_table
from components.theme import section
from src import cache
from src import visualizations as V
from src.semantic_layer import format_value, metric
from src.session_manager import get_filters

page_header("Carrier Performance", "Carrier reliability, reschedules and scan compliance")
f = get_filters()
k = cache.kpis(("dea", "total_reschedules", "x41_rate", "x42_rate", "shipments"), f)
if empty_guard(k["shipments"]):
    st.stop()

for col, (label, key) in zip(
    st.columns(4),
    [
        ("DEA Success Rate", "dea"),
        ("Total Reschedules", "total_reschedules"),
        ("Scan X41 Rate", "x41_rate"),
        ("Scan X42 Rate", "x42_rate"),
    ],
):
    col.metric(label, format_value(k[key], metric(key).unit), border=True)

section("Carrier summary")
with st.container(border=True):
    table = cache.grouped(
        ("shipments", "dea", "total_reschedules", "x41_rate"),
        f,
        ("carrier",),
        order_by="shipments",
        ascending=False,
    )
    metric_table(table, key="carrier_summary", height=300)

section("DEA miss root causes")
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Shipments by DEA Miss Type")
        miss = cache.reason_pareto("dea_miss", f)
        if miss.empty:
            st.info("No DEA misses match the current filters.")
        else:
            V.show(
                V.bar_chart(miss, "reason", "value", horizontal=True,
                            title="Shipments by DEA Miss Type"),
                "carrier_dea_miss",
                height=340,
            )
with right:
    with st.container(border=True):
        st.subheader("Shipments by Warehouse Type and DEA Status")
        wh = cache.grouped(("shipments",), f, ("warehouse_type", "dea_status"))
        V.show(
            V.bar_chart(
                wh,
                "warehouse_type",
                "shipments",
                color="dea_status",
                barmode="stack",
                title="Shipments by Warehouse Type and DEA Status",
            ),
            "carrier_warehouse_dea",
            filter_key="warehouse_type",
            height=340,
        )

section("Scan milestone comparison")
with st.container(border=True):
    scans = cache.grouped(("x41_rate", "x42_rate"), f, ("carrier",), order_by="x41_rate", ascending=False)
    long = scans.melt(
        id_vars=["carrier"],
        value_vars=["x41_rate", "x42_rate"],
        var_name="scan",
        value_name="rate",
    )
    long["scan"] = long["scan"].map({"x41_rate": "X41", "x42_rate": "X42"})
    fig = px.bar(
        long,
        x="carrier",
        y="rate",
        color="scan",
        barmode="group",
        title="Scan X41 vs X42 by Carrier",
        color_discrete_sequence=["#1F5AA6", "#0F9D9A"],
    )
    fig.update_yaxes(tickformat=".1%", title_text="Scan rate")
    V.show(fig, "carrier_scans", filter_key="carrier", height=340)

st.caption(
    "DEA miss root causes always exclude on-time shipments (`dea_success = 'N'`). "
    "Use the sidebar filters for carrier, country, volume type or PDD date range."
)
