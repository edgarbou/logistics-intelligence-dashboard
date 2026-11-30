"""Defects & Concessions — mirrors Project.pbix Page 3."""
from __future__ import annotations

import plotly.express as px
import streamlit as st

from components.navigation import empty_guard, page_header
from components.tables import metric_table
from components.theme import PALETTE, section
from src import cache
from src import visualizations as V
from src.semantic_layer import format_value, metric
from src.session_manager import get_filters

page_header("Defects & Concessions", "Customer defects, concessions and contact drivers")
f = get_filters()
k = cache.kpis(("conceded_units", "kpu", "contacts", "contact_rate_per_1k", "shipments"), f)
if empty_guard(k["shipments"]):
    st.stop()

for col, (label, key) in zip(
    st.columns(4),
    [
        ("Total Concessions", "conceded_units"),
        ("Concession Rate", "kpu"),
        ("Total Contacts", "contacts"),
        ("Contact Rate (per 1K)", "contact_rate_per_1k"),
    ],
):
    col.metric(label, format_value(k[key], metric(key).unit), border=True)

section("Concessions and contacts")
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Concessions by Bucket")
        bucket = cache.grouped(("conceded_units",), f, ("concession_reason",))
        bucket = bucket.sort_values("conceded_units", ascending=False).head(10)
        if bucket.empty:
            st.info("No concessions match the current filters.")
        else:
            fig = px.pie(
                bucket,
                names="concession_reason",
                values="conceded_units",
                hole=0.45,
                color_discrete_sequence=PALETTE,
                title="Concessions by Bucket",
            )
            fig.update_traces(textinfo="label+percent")
            V.show(fig, "defects_concession_donut", height=340)
with right:
    with st.container(border=True):
        st.subheader("Contacts by CS Bucket")
        contacts = cache.grouped(
            ("contacts",), f, ("contact_reason",), order_by="contacts", ascending=False, top_n=12
        )
        V.show(
            V.bar_chart(contacts, "contact_reason", "contacts", horizontal=True,
                        title="Contacts by CS Bucket"),
            "defects_contacts",
            filter_key="contact_reason",
            height=340,
        )

section("Concessions by network type and bucket")
with st.container(border=True):
    network = cache.grouped(("conceded_units",), f, ("network_type", "concession_reason"))
    V.show(
        V.bar_chart(
            network,
            "network_type",
            "conceded_units",
            color="concession_reason",
            barmode="stack",
            title="Concessions by Network Type and Bucket",
        ),
        "defects_network_bucket",
        filter_key="network_type",
        height=360,
    )

section("Origin node summary")
with st.container(border=True):
    origin = cache.grouped(
        ("shipments", "conceded_units", "kpu", "contacts"),
        f,
        ("origin_node",),
        order_by="shipments",
        ascending=False,
        top_n=20,
    )
    metric_table(origin, key="defects_origin", height=420)

st.caption(
    "Concession Rate and Total Concessions count shipments with a non-empty concession bucket. "
    "Contact Rate is contacts per 1,000 shipments."
)
