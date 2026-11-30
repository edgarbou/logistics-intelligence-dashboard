"""Compact top-of-page filters for the Power BI-parity pages.

Only the slicers used in the Power BI report are exposed: country, carrier and volume type,
plus a date range on the main PDD timeline. The underlying filter engine still supports the
other fields for the assistant's analysis tools.
"""
from __future__ import annotations

from datetime import date

import streamlit as st

from src import cache
from src.filters import LIST_FILTERS, normalise
from src.semantic_layer import DATE_DIMENSIONS
from src.session_manager import reset_filters, set_filters

SIMPLE_FILTERS = ("country", "carrier", "volume_type")


def _seed(f: dict) -> None:
    ss = st.session_state
    for key in SIMPLE_FILTERS:
        ss[f"w_{key}"] = list(f[key])
    ss["w_date_range"] = tuple(d for d in (f["date_from"], f["date_to"]) if d) or ()
    ss._sync_widgets = False


def render_filter_panel() -> dict:
    ss = st.session_state
    f = normalise(ss.filters)
    if ss.get("_sync_widgets") or "w_country" not in ss:
        _seed(f)

    new = dict(f)
    new["date_dim"] = "pdd"

    bounds = cache.date_bounds(DATE_DIMENSIONS["pdd"][1])
    dmin = bounds["min"] or date(2024, 1, 1)
    dmax = bounds["max"] or date(2024, 12, 31)

    with st.container(border=True):
        st.caption("Filters")
        c1, c2, c3, c4, c5 = st.columns([1.35, 1, 1, 1, 0.8], vertical_alignment="bottom")

        with c1:
            rng = st.date_input(
                "Date range (PDD)",
                key="w_date_range",
                min_value=date(2000, 1, 1),
                max_value=date(2100, 12, 31),
                format="YYYY-MM-DD",
                help=f"Promised Delivery Date. Available {dmin} → {dmax}. Leave empty for all dates.",
            )

        if isinstance(rng, (tuple, list)) and len(rng) == 2:
            new["date_from"], new["date_to"] = rng[0], rng[1]
        elif isinstance(rng, (tuple, list)) and len(rng) == 1:
            new["date_from"], new["date_to"] = rng[0], None
        else:
            new["date_from"] = new["date_to"] = None

        labels = {**LIST_FILTERS}
        for col, key in zip((c2, c3, c4), SIMPLE_FILTERS):
            label = labels[key][0]
            selected = ss.get(f"w_{key}", [])
            options = list(dict.fromkeys([*selected, *cache.distinct_values(key, new, key, None, 1000)]))
            with col:
                new[key] = st.multiselect(
                    label,
                    options,
                    key=f"w_{key}",
                    placeholder="All",
                    help="Options depend on the other active filters. Empty = all.",
                )

        with c5:
            if st.button("Reset", width="stretch", help="Clear country, carrier, volume type and dates"):
                reset_filters()
                st.rerun()
            st.caption(f"{sum(1 for _ in _active(f))} active")

    new = normalise(new)
    if new != f:
        set_filters(new, sync=False)
    return new


def _active(f: dict):
    for key in SIMPLE_FILTERS:
        if f.get(key):
            yield key
    if f.get("date_from") or f.get("date_to"):
        yield "date"
