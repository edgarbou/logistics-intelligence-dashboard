"""Geographic Analysis — country map, postal areas and delivery hotspots."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from components.navigation import empty_guard, page_header
from components.tables import metric_table
from components.theme import section
from src import cache
from src import visualizations as V
from src.semantic_layer import format_value, metric
from src.session_manager import get_filters

page_header("Geographic Analysis", "Country performance, postal areas and delivery hotspots")
f = get_filters()

k = cache.kpis(("shipments", "dea", "on_time_delivery_rate", "kpu"), f)
if empty_guard(k["shipments"]):
    st.stop()

country_df = cache.grouped(
    ("shipments", "dea", "on_time_delivery_rate", "kpu", "avg_delivery_delay"),
    f,
    ("country",),
    order_by="shipments",
    ascending=False,
)

for col, (label, key) in zip(
    st.columns(4),
    [
        ("Countries", None),
        ("Total Shipments", "shipments"),
        ("DEA Success Rate", "dea"),
        ("On-Time Delivery Rate", "on_time_delivery_rate"),
    ],
):
    if key is None:
        col.metric(label, f"{len(country_df)}", border=True)
    else:
        col.metric(label, format_value(k[key], metric(key).unit), border=True)

section("Country map", "Choose the KPI shown on the map. Hover a country for exact values.")
map_key = st.selectbox(
    "Map metric",
    ["dea", "on_time_delivery_rate", "kpu", "shipments"],
    format_func=lambda key: metric(key).label,
    key="geo_map_metric",
)
map_df = cache.grouped((map_key,), f, ("country_iso3", "country_name"))
with st.container(border=True):
    V.show(
        V.choropleth(map_df, map_key, title=f"{metric(map_key).label} by Country"),
        "geo_map",
        height=540,
    )

section("Country performance")
with st.container(border=True):
    metric_table(country_df, key="geo_country_table", height=300)

section("Postal areas")
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Top Postal Areas by Shipments")
        postal = cache.grouped(
            ("shipments", "dea", "kpu"),
            f,
            ("postal_area",),
            order_by="shipments",
            ascending=False,
            top_n=15,
        )
        postal = postal[postal["postal_area"].notna()]
        if postal.empty:
            st.info("No postal-area data matches the current filters.")
        else:
            V.show(
                V.treemap(postal, ["postal_area"], "shipments", "dea",
                          title="Postal Areas — size = shipments, colour = DEA"),
                "geo_postal_treemap",
                height=380,
            )
with right:
    with st.container(border=True):
        st.subheader("Delivery Delay by Postal Area and Month")
        delay = cache.grouped(
            ("avg_delivery_delay", "shipments"),
            f,
            ("postal_area",),
            granularity="month",
        )
        delay = delay[delay["postal_area"].notna()]
        if delay.empty:
            st.info("No delay data matches the current filters.")
        else:
            top_areas = (
                delay.groupby("postal_area")["shipments"].sum().nlargest(12).index
            )
            delay = delay[delay["postal_area"].isin(top_areas)].copy()
            delay["period"] = pd.to_datetime(delay["period"]).dt.strftime("%Y-%m")
            V.show(
                V.heatmap(
                    delay,
                    "period",
                    "postal_area",
                    "avg_delivery_delay",
                    title="Average Delivery Delay by Postal Area and Month",
                ),
                "geo_delay_heatmap",
                height=380,
            )

section("Postal code ranking")
with st.container(border=True):
    codes = cache.grouped(
        ("shipments", "dea", "kpu", "avg_delivery_delay"),
        f,
        ("dest_postal_code",),
        order_by="shipments",
        ascending=False,
        top_n=20,
    )
    codes = codes[codes["dest_postal_code"].notna()]
    metric_table(codes, key="geo_postal_codes", height=380)

st.caption(
    "Postal area = first 2 digits for DE/ES/FR/IT, first digit for AT/LU, or outward letters for the UK. "
    "Use the filters at the top to focus on a country, carrier, volume type or date range."
)
