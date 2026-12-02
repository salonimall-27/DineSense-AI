"""Module 7: Pricing & Service Analysis."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from utils.analytics import compute_correlations, get_price_analysis, get_rated_subset
from utils.ui_components import render_global_filters, render_top_navbar
from utils.visualizations import (
    DARK_LAYOUT,
    plot_correlation_heatmap,
    plot_price_distribution,
    plot_service_by_price,
)


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
render_top_navbar("Pricing & Service Analysis", filtered_count=len(filtered_df))

if filtered_df.empty:
    st.warning("No restaurants match the active filters.")
    st.stop()

price_df = get_price_analysis(filtered_df)
rated_df = get_rated_subset(filtered_df)

c1, c2 = st.columns(2)
with c1:
    if not price_df.empty:
        st.plotly_chart(plot_price_distribution(price_df), use_container_width=True)
    else:
        st.info("Price range column unavailable.")
with c2:
    if not price_df.empty:
        st.plotly_chart(plot_service_by_price(price_df), use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    if not rated_df.empty and "price_range" in rated_df.columns and rated_df["price_range"].notna().any():
        temp = rated_df.dropna(subset=["price_range"]).copy()
        temp["Price Tier"] = "Tier " + temp["price_range"].astype(int).astype(str)
        fig_box = px.box(
            temp.sort_values("price_range"),
            x="Price Tier",
            y="aggregate_rating",
            color="Price Tier",
            color_discrete_sequence=["#06B6D4", "#3B82F6", "#8B5CF6", "#EC4899"],
            labels={"aggregate_rating": "Aggregate Rating"},
        )
        fig_box.update_layout(**DARK_LAYOUT, title="Rating Distribution by Price Tier", showlegend=False, height=390)
        st.plotly_chart(fig_box, use_container_width=True)
with c4:
    corr_df = compute_correlations(filtered_df)
    if not corr_df.empty:
        st.plotly_chart(plot_correlation_heatmap(corr_df), use_container_width=True)
    else:
        st.info("Insufficient numeric columns for correlation matrix.")

st.info(
    "**Analytical Note:** Observed differences in ratings or service adoption across price categories reflect "
    "descriptive patterns in the dataset and do **not** establish causal relationships."
)

if "avg_cost_for_two" in filtered_df.columns and "currency" in filtered_df.columns:
    st.markdown("### Average Cost for Two by Currency")
    cost_summary = (
        filtered_df.dropna(subset=["avg_cost_for_two"])
        .groupby("currency")["avg_cost_for_two"]
        .agg(["count", "mean", "median", "min", "max"])
        .round(1)
        .reset_index()
    )
    st.dataframe(cost_summary, use_container_width=True)

if not price_df.empty:
    st.markdown("### Price Tier Performance Table")
    st.dataframe(price_df, use_container_width=True)
