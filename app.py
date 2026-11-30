"""Logistics Intelligence Platform — Streamlit entry point.

Run locally: `python -m streamlit run app.py`

The visible app mirrors the three pages in Project.pbix and adds the DeepSeek AI Assistant.
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Logistics Intelligence Platform",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

from components.filter_panel import render_filter_panel  # noqa: E402
from components.theme import apply_theme  # noqa: E402
from src.database import get_connection  # noqa: E402
from src.session_manager import PAGES, init_state  # noqa: E402

apply_theme()
init_state()

try:
    get_connection()
except FileNotFoundError as err:
    st.error(f"Dataset not available: {err}")
    st.stop()

pages = {
    key: st.Page(
        p["file"],
        title=p["title"],
        icon=p["icon"],
        url_path=key,
        help=p.get("help"),
        default=key == "executive",
    )
    for key, p in PAGES.items()
}

nav = st.navigation(
    [pages[k] for k in ("executive", "carrier", "defects", "assistant")],
    position="top",
)

# Navigation requested by the AI assistant (or any component) in the previous run.
target = st.session_state.pop("_nav_target", None)
if target and pages[target].url_path != nav.url_path:
    st.switch_page(pages[target])

st.sidebar.markdown("## 📦 Logistics Intelligence")
render_filter_panel()
st.sidebar.caption(
    "Data: 955,828 shipments · 2024 · Streamlit, DuckDB, Parquet, Plotly & DeepSeek."
)

nav.run()
