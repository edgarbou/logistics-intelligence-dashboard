"""Executive Overview — mirrors Project.pbix Page 1."""
from __future__ import annotations

import plotly.express as px
import streamlit as st

from components.navigation import empty_guard, page_header
from components.theme import PALETTE, section
from src import cache
from src import visualizations as V
from src.semantic_layer import format_value, metric
from src.session_manager import get_filters

page_header("Executive Overview", "Overall logistics performance at a glance")
f = get_filters()
k = cache.kpis(("shipments", "packages", "dea", "kpu", "contacts"), f)
if empty_guard(k["shipments"]):
    st.stop()

kpi_defs = [
    ("Total Shipments", "shipments"),
    ("Total Packages", "packages"),
    ("DEA Success Rate", "dea"),
    ("Concession Rate", "kpu"),
    ("Total Contacts", "contacts"),
]
for col, (label, key) in zip(st.columns(5), kpi_defs):
    col.metric(label, format_value(k[key], metric(key).unit), border=True)

section("Shipments and concessions")
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Total Shipments by Carrier")
        carrier_df = cache.grouped(
            ("shipments",), f, ("carrier",), order_by="shipments", ascending=False, top_n=12
        )
        V.show(
            V.bar_chart(carrier_df, "carrier", "shipments", horizontal=True,
                        title="Total Shipments by Carrier"),
            "exec_carrier",
            filter_key="carrier",
            height=360,
        )
with right:
    with st.container(border=True):
        st.subheader("Shipments by Concession Bucket")
        bucket_df = cache.grouped(("conceded_units",), f, ("concession_reason",))
        bucket_df = bucket_df.sort_values("conceded_units", ascending=False).head(10)
        if bucket_df.empty:
            st.info("No concessions match the current filters.")
        else:
            fig = px.pie(
                bucket_df,
                names="concession_reason",
                values="conceded_units",
                hole=0.45,
                color_discrete_sequence=PALETTE,
                title="Shipments by Concession Bucket",
            )
            fig.update_traces(textinfo="label+percent")
            V.show(fig, "exec_concession_donut", height=360)

section("Shipments by country and network type")
with st.container(border=True):
    geo_df = cache.grouped(("shipments",), f, ("country", "network_type"))
    V.show(
        V.bar_chart(
            geo_df,
            "country",
            "shipments",
            color="network_type",
            barmode="stack",
            title="Total Shipments by Country and Network Type",
        ),
        "exec_country_network",
        filter_key="country",
        height=380,
    )

st.caption(
    "Concession Rate is the share of shipments with a non-empty concession bucket. "
    "Use the sidebar filters to narrow country, carrier, volume type or PDD date range."
)
