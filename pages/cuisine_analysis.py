"""Module 5: Cuisine Intelligence."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from utils.analytics import get_cuisine_summary
from utils.ui_components import render_global_filters, render_top_navbar
from utils.visualizations import DARK_LAYOUT, PALETTE, plot_top_cuisines


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
render_top_navbar("Cuisine Intelligence", filtered_count=len(filtered_df))

if "cuisines" not in filtered_df.columns or filtered_df.empty:
    st.warning("Cuisine data is unavailable for the active selection.")
    st.stop()

cuisine_df = get_cuisine_summary(filtered_df)
if cuisine_df.empty:
    st.info("No specified cuisines found in the active dataset.")
    st.stop()

c_top1, c_top2 = st.columns(2)
with c_top1:
    top_n = st.radio("Display Top N Cuisines", [10, 20], horizontal=True)
with c_top2:
    min_obs = st.slider("Minimum Outlets for Rating Ranking", 1, max(2, min(30, int(cuisine_df["restaurant_count"].max()))), min(5, int(cuisine_df["restaurant_count"].max())))

st.plotly_chart(plot_top_cuisines(cuisine_df, top_n=top_n), use_container_width=True)

col_a, col_b = st.columns(2)
with col_a:
    elig = cuisine_df[cuisine_df["restaurant_count"] >= min_obs].dropna(subset=["avg_rating"])
    best_rated = elig.sort_values("avg_rating", ascending=False).head(15)
    fig_r = px.bar(
        best_rated.sort_values("avg_rating"),
        x="avg_rating",
        y="cuisine",
        orientation="h",
        color="restaurant_count",
        color_continuous_scale=["#3B82F6", "#8B5CF6", "#06B6D4"],
        text="avg_rating",
        labels={"avg_rating": "Average Rating", "cuisine": "Cuisine", "restaurant_count": "Outlets"},
    )
    fig_r.update_layout(**DARK_LAYOUT, title=f"Highest-Rated Cuisines (n >= {min_obs})", height=430)
    fig_r.update_traces(texttemplate="%{text:.2f}", textposition="outside")
    st.plotly_chart(fig_r, use_container_width=True)

with col_b:
    top_pie = cuisine_df.head(10).copy()
    fig_d = px.treemap(
        top_pie,
        path=["cuisine"],
        values="restaurant_count",
        color="avg_rating",
        color_continuous_scale=["#3B82F6", "#8B5CF6", "#06B6D4"],
    )
    fig_d.update_layout(**DARK_LAYOUT, title="Cuisine Market Share Treemap (Top 10)", height=430)
    st.plotly_chart(fig_d, use_container_width=True)

# Interactive Cuisine Comparison
st.markdown("### Compare Selected Cuisines")
default_cuisines = cuisine_df["cuisine"].head(4).tolist()
selected = st.multiselect(
    "Choose 2 or more cuisines to benchmark",
    options=cuisine_df["cuisine"].tolist(),
    default=default_cuisines,
)
if selected:
    comp = cuisine_df[cuisine_df["cuisine"].isin(selected)].copy()
    fig_cmp = px.scatter(
        comp,
        x="restaurant_count",
        y="avg_rating",
        size="total_votes" if comp["total_votes"].max() > 0 else None,
        color="cuisine",
        text="cuisine",
        color_discrete_sequence=PALETTE,
        labels={"restaurant_count": "Restaurant Count", "avg_rating": "Average Rating", "total_votes": "Total Votes"},
    )
    fig_cmp.update_traces(textposition="top center")
    fig_cmp.update_layout(**DARK_LAYOUT, title="Cuisine Volume vs. Rating Comparison", height=400)
    st.plotly_chart(fig_cmp, use_container_width=True)
    st.dataframe(comp, use_container_width=True)
