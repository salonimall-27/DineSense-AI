"""Module 6: Customer Rating & Engagement Analysis."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.analytics import (
    compute_kpis,
    get_rated_subset,
    get_rating_tier_breakdown,
)
from utils.ui_components import render_global_filters, render_top_navbar
from utils.visualizations import (
    DARK_LAYOUT,
    plot_rating_distribution,
    plot_rating_tiers,
    plot_rating_vs_votes,
)


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
render_top_navbar("Ratings & Engagement Analysis", filtered_count=len(filtered_df))

if filtered_df.empty or "aggregate_rating" not in filtered_df.columns:
    st.warning("Rating data is unavailable for the active selection.")
    st.stop()

kpis = compute_kpis(filtered_df)
rated_df = get_rated_subset(filtered_df)
unrated_df = filtered_df[~filtered_df.index.isin(rated_df.index)]

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Rated Restaurants</div>'
        f'<div class="ds-kpi-value">{len(rated_df):,}</div>'
        f'<div class="ds-kpi-sub">Mean rating: {kpis["avg_rating"] or "N/A"}</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Unrated (0.0 / Not Rated)</div>'
        f'<div class="ds-kpi-value">{len(unrated_df):,}</div>'
        f'<div class="ds-kpi-sub">Excluded from mean rating</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    med_votes = int(filtered_df["votes"].median()) if "votes" in filtered_df.columns else 0
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Median Votes / Outlet</div>'
        f'<div class="ds-kpi-value">{med_votes:,}</div>'
        f'<div class="ds-kpi-sub">Total votes: {kpis["total_votes"]:,}</div></div>',
        unsafe_allow_html=True,
    )
with c4:
    poor_count = int((rated_df["aggregate_rating"] < 2.5).sum()) if not rated_df.empty else 0
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Poorly Rated (&lt; 2.5)</div>'
        f'<div class="ds-kpi-value">{poor_count:,}</div>'
        f'<div class="ds-kpi-sub">Distinct from unrated 0.0</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

r1, r2 = st.columns(2)
with r1:
    st.plotly_chart(plot_rating_distribution(filtered_df, rated_only=True), use_container_width=True)
with r2:
    tier_df = get_rating_tier_breakdown(filtered_df)
    st.plotly_chart(plot_rating_tiers(tier_df), use_container_width=True)

r3, r4 = st.columns(2)
with r3:
    st.plotly_chart(plot_rating_vs_votes(filtered_df), use_container_width=True)
with r4:
    if "votes" in filtered_df.columns:
        fig_v = px.histogram(
            filtered_df,
            x="votes",
            nbins=30,
            color_discrete_sequence=["#8B5CF6"],
            labels={"votes": "Customer Votes"},
        )
        fig_v.update_layout(**DARK_LAYOUT, title="Customer Votes Distribution", height=390)
        st.plotly_chart(fig_v, use_container_width=True)

# High-rated vs Low-rated tables
t1, t2 = st.columns(2)
cols = [c for c in ("restaurant_name", "city", "cuisines", "aggregate_rating", "votes", "price_range") if c in rated_df.columns]
with t1:
    st.markdown("#### Top High-Rated Restaurants (Min 25 Votes)")
    high = rated_df[rated_df["votes"] >= 25] if "votes" in rated_df.columns else rated_df
    if high.empty:
        high = rated_df
    st.dataframe(high.sort_values(["aggregate_rating", "votes"], ascending=False)[cols].head(10), use_container_width=True)
with t2:
    st.markdown("#### Low-Rated Restaurants (Excluding Unrated 0.0)")
    low = rated_df[rated_df["aggregate_rating"] < 3.2]
    if low.empty:
        st.info("No rated restaurants below 3.2 in the current selection.")
    else:
        st.dataframe(low.sort_values(["aggregate_rating", "votes"], ascending=[True, False])[cols].head(10), use_container_width=True)
