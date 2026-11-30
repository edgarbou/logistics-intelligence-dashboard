"""Advanced Analytics & Data Explorer — no-code analysis builder + SQL Lab."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components.navigation import page_header
from components.tables import column_config
from components.theme import section
from src import cache
from src import visualizations as V
from src.ai_tools import _filtered_sql
from src.database import QueryTimeout, query_df
from src.semantic_layer import (
    AGGREGATIONS,
    DIMENSIONS,
    GRANULARITIES,
    MEASURES,
    METRICS,
    metric,
    stat_key,
)
from src.session_manager import get_filters
from src.sql_validator import SQLValidationError, validate_sql

DIM_OPTS = ["(none)", *DIMENSIONS]
CHART_LABELS = {
    "bar": "Bar chart",
    "grouped_bar": "Grouped bar chart",
    "stacked_bar": "Stacked bar chart",
    "line": "Line chart",
    "area": "Area chart",
    "heatmap": "Heatmap",
    "treemap": "Treemap",
    "scatter": "Scatter plot",
    "pivot": "Pivot table",
    "table": "Detailed data table",
}


def _dim_label(key: str) -> str:
    return "(none)" if key == "(none)" else DIMENSIONS[key].label


def _available_charts(metrics: list[str], dims: list[str], use_time: bool) -> list[str]:
    charts: list[str] = []
    if use_time:
        charts += ["line", "area", "bar"]
        if dims:
            charts += ["stacked_bar", "heatmap"]
    elif dims:
        charts += ["bar", "grouped_bar"]
        if len(dims) == 2:
            charts += ["stacked_bar", "heatmap"]
        charts += ["treemap"]
        if len(metrics) >= 2:
            charts.append("scatter")
    charts += ["pivot", "table"]
    return list(dict.fromkeys(charts))


page_header("Advanced Analytics & Data Explorer", "Build any analysis from the shared KPI layer")
f = get_filters()

ss = st.session_state
ss.setdefault("adv_metrics", ["dea"])
ss.setdefault("adv_primary", "carrier")
ss.setdefault("adv_secondary", "(none)")
ss.setdefault("adv_use_time", False)
ss.setdefault("adv_chart", "bar")
ss.setdefault("adv_sort", "dea")
ss.setdefault("adv_asc", False)

if "adv_measure" not in ss:
    ss.adv_measure = next(iter(MEASURES))
if "adv_agg" not in ss:
    ss.adv_agg = "mean"


def _add_custom_measure() -> None:
    key = stat_key(ss.adv_measure, ss.adv_agg)
    ss.adv_metrics = list(dict.fromkeys([*ss.get("adv_metrics", []), key]))


with st.container(border=True):
    st.subheader("Build an analysis")

    mc1, mc2, mc3 = st.columns([2.2, 1, 1], vertical_alignment="bottom")
    with mc1:
        st.selectbox(
            "Custom measure",
            list(MEASURES),
            format_func=lambda c: MEASURES[c][0],
            key="adv_measure",
            help="Choose a numeric column to add with a custom aggregation.",
        )
    with mc2:
        st.selectbox(
            "Aggregation",
            list(AGGREGATIONS),
            format_func=lambda a: AGGREGATIONS[a][0],
            key="adv_agg",
        )
    with mc3:
        st.button("Add custom measure", key="adv_add", on_click=_add_custom_measure,
                  width="stretch")

    metric_options = list(
        dict.fromkeys([*METRICS, *[m for m in ss.adv_metrics if str(m).startswith("stat:")]])
    )
    sel_metrics = st.multiselect(
        "KPIs / measures",
        metric_options,
        key="adv_metrics",
        format_func=lambda k: metric(k).label,
        max_selections=6,
        help="Select one or more KPIs. Custom measures appear after you add them.",
    )

    if not sel_metrics:
        st.info("Select at least one KPI to build an analysis.")
        st.stop()

    d1, d2, d3, d4 = st.columns(4)
    primary = d1.selectbox("Primary dimension", DIM_OPTS, format_func=_dim_label, key="adv_primary")
    secondary = d2.selectbox(
        "Secondary dimension",
        [d for d in DIM_OPTS if d == "(none)" or d != primary],
        format_func=_dim_label,
        key="adv_secondary",
    )
    use_time = d3.toggle("Add time dimension", key="adv_use_time")
    gran = d4.selectbox(
        "Time granularity",
        list(GRANULARITIES),
        format_func=GRANULARITIES.get,
        key="adv_gran",
        disabled=not use_time,
    )

    dims = [d for d in (primary, secondary) if d != "(none)"]
    charts = _available_charts(sel_metrics, dims, use_time)
    if ss.get("adv_chart") not in charts:
        ss.adv_chart = charts[0]

    c1, c2, c3, c4 = st.columns(4)
    chart_type = c1.selectbox(
        "Chart type",
        charts,
        format_func=CHART_LABELS.get,
        key="adv_chart",
    )
    sort_opts = ["(default)", "n_units", *sel_metrics, *dims]
    if ss.get("adv_sort") not in sort_opts:
        ss.adv_sort = "(default)"
    sort_by = c2.selectbox("Sort by", sort_opts, key="adv_sort")
    ascending = c3.toggle("Ascending", key="adv_asc")
    top_n = c4.number_input("Top / bottom N", 1, 2000, 20, key="adv_top")
    min_units = st.number_input("Minimum units per group", 0, 1_000_000, 0, step=10, key="adv_min")

order_by = sort_by if sort_by not in ("(default)", "n_units") and sort_by in sel_metrics else None
top_limit = int(top_n) if (dims and not use_time) else None

try:
    df = cache.grouped(
        tuple(sel_metrics),
        f,
        tuple(dims),
        gran if use_time else None,
        int(min_units),
        order_by,
        bool(ascending),
        top_limit,
    )
except Exception as err:
    st.error(f"Could not build this analysis: {err}")
    st.stop()

if sort_by in ("n_units", *dims):
    df = df.sort_values(sort_by, ascending=bool(ascending))
if use_time and not df.empty:
    df["period"] = pd.to_datetime(df["period"])

if df.empty:
    st.info("No rows match this configuration. Try removing a filter or lowering the minimum sample size.")
    st.stop()

title = ", ".join(metric(m).label for m in sel_metrics)
if dims:
    title += " by " + ", ".join(_dim_label(d) for d in dims)
if use_time:
    title += f" ({GRANULARITIES[gran]})"

xd = "period" if use_time else (dims[0] if dims else None)
color = dims[0] if (use_time and dims) else (dims[1] if len(dims) == 2 else None)
fig = None

if chart_type in ("line", "area"):
    plot_df = df.copy()
    if use_time:
        plot_df["period"] = pd.to_datetime(plot_df["period"])
    if color:
        fig = px.line(
            plot_df,
            x=xd,
            y=sel_metrics[0],
            color=color,
            title=title,
            markers=True,
            color_discrete_sequence=V.PALETTE,
        )
        if chart_type == "area":
            fig.update_traces(fill="tozeroy")
    elif len(sel_metrics) == 1:
        fig = px.line(plot_df, x=xd, y=sel_metrics[0], title=title, markers=True,
                      color_discrete_sequence=V.PALETTE)
        if chart_type == "area":
            fig.update_traces(fill="tozeroy")
    else:
        long = plot_df.melt(id_vars=[xd], value_vars=sel_metrics, var_name="metric", value_name="value")
        long["metric"] = long["metric"].map(lambda key: metric(key).label)
        fig = px.line(long, x=xd, y="value", color="metric", title=title, markers=True,
                      color_discrete_sequence=V.PALETTE)
    fig.update_xaxes(title_text=V.label_of(xd))

elif chart_type in ("bar", "grouped_bar", "stacked_bar"):
    barmode = "stack" if chart_type == "stacked_bar" else "group"
    if use_time and dims:
        fig = px.bar(df, x="period", y=sel_metrics[0], color=color, barmode=barmode, title=title,
                     color_discrete_sequence=V.PALETTE)
        fig.update_xaxes(title_text="Period")
    elif len(sel_metrics) > 1 and not color:
        long = df.melt(id_vars=[xd], value_vars=sel_metrics, var_name="metric", value_name="value")
        long["metric"] = long["metric"].map(lambda key: metric(key).label)
        fig = px.bar(long, x=xd, y="value", color="metric", barmode=barmode, title=title,
                     color_discrete_sequence=V.PALETTE)
        fig.update_xaxes(type="category" if not use_time else None)
    else:
        fig = px.bar(df, x=xd, y=sel_metrics[0], color=color, barmode=barmode, title=title,
                     color_discrete_sequence=V.PALETTE)
        fig.update_xaxes(type="category" if not use_time else None)

elif chart_type == "heatmap":
    hx, hy = ("period", dims[0]) if use_time else (dims[1], dims[0])
    heat = df.copy()
    if use_time:
        heat["period"] = pd.to_datetime(heat["period"]).dt.strftime("%Y-%m-%d")
    fig = V.heatmap(heat, hx, hy, sel_metrics[0], title=title)

elif chart_type == "treemap":
    fig = V.treemap(df.dropna(subset=dims), dims, "n_units", sel_metrics[0], title=f"{title} (size = units)")

elif chart_type == "scatter":
    fig = V.scatter(
        df,
        sel_metrics[0],
        sel_metrics[1],
        label=dims[0] if dims else None,
        color=dims[1] if len(dims) == 2 else None,
        title=title,
        trendline=True,
    )

if fig is not None:
    V.show(fig, "adv_chart_fig", height=520)

if chart_type == "pivot" and dims:
    idx = dims[0]
    cols = "period" if use_time else (dims[1] if len(dims) == 2 else None)
    pivot_df = df.copy()
    if use_time:
        pivot_df["period"] = pd.to_datetime(pivot_df["period"]).dt.strftime("%Y-%m")
    if cols:
        pv = pivot_df.pivot_table(index=idx, columns=cols, values=sel_metrics[0], aggfunc="first")
    else:
        pv = pivot_df.set_index(idx)[[sel_metrics[0]]]
    st.markdown(f"**{metric(sel_metrics[0]).label}** — rows: {_dim_label(idx)}")
    st.dataframe(pv, width="stretch")

section("Result table")
st.caption(f"{len(df):,} rows · {int(df['n_units'].sum()):,} units in scope")
st.dataframe(
    df,
    hide_index=True,
    width="stretch",
    column_config=column_config(df),
    height=min(38 * len(df) + 40, 520),
)
st.download_button(
    "⬇ Export result as CSV",
    df.to_csv(index=False).encode("utf-8"),
    file_name="analysis_result.csv",
    mime="text/csv",
    key="adv_download",
)

with st.expander("SQL Lab — validated read-only DuckDB SQL"):
    st.caption(
        "Tables: `shipments` (one row per shipment), `contacts`, `concessions`. "
        "Only SELECT/WITH is allowed; identifiers cannot be returned; max 1,000 rows; 15 s timeout."
    )
    sql = st.text_area(
        "SQL",
        "SELECT carrier, country, COUNT(*) AS units,\n"
        "       AVG(CASE WHEN dea_success = 'Y' THEN 1 WHEN dea_success = 'N' THEN 0 END) AS dea\n"
        "FROM shipments\nGROUP BY ALL\nORDER BY units DESC",
        height=150,
        key="adv_sql",
    )
    apply_filters = st.checkbox("Apply dashboard filters", True, key="adv_sql_filters")
    if st.button("Run query", key="adv_sql_run"):
        try:
            validated = validate_sql(sql, limit=1000)
            final_sql, params = (
                _filtered_sql(validated.sql, f) if apply_filters else (validated.sql, [])
            )
            result = query_df(final_sql, params, timeout_s=15)
            st.success(f"{len(result):,} rows")
            st.dataframe(result, hide_index=True, width="stretch")
            st.download_button(
                "⬇ Export SQL result",
                result.to_csv(index=False).encode("utf-8"),
                file_name="sql_result.csv",
                mime="text/csv",
                key="adv_sql_download",
            )
        except SQLValidationError as err:
            st.error(f"Rejected by validator: {err}")
        except QueryTimeout as err:
            st.error(str(err))
        except Exception as err:
            st.error(f"Query failed: {str(err).splitlines()[0][:300]}")
