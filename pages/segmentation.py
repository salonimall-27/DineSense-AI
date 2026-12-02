"""Module 10: Restaurant Segmentation & K-Means Clustering."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from utils.analytics import assign_rule_based_segments, perform_kmeans_segmentation
from utils.ui_components import render_global_filters, render_top_navbar
from utils.visualizations import DARK_LAYOUT, PALETTE, plot_clusters_scatter


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
render_top_navbar("Restaurant Segmentation", filtered_count=len(filtered_df))

if filtered_df.empty:
    st.warning("No records match the current filters.")
    st.stop()

st.markdown("### 1. Rule-Based Business Segmentation")
seg_df = assign_rule_based_segments(filtered_df)
seg_counts = seg_df["business_segment"].value_counts().reset_index()
seg_counts.columns = ["Segment", "Count"]

c1, c2 = st.columns([1.2, 1])
with c1:
    fig_seg = px.bar(
        seg_counts,
        x="Count",
        y="Segment",
        orientation="h",
        color="Segment",
        text="Count",
        color_discrete_sequence=PALETTE,
    )
    fig_seg.update_traces(textposition="outside", showlegend=False)
    fig_seg.update_layout(**DARK_LAYOUT, title="Restaurant Distribution by Business Segment", height=370)
    st.plotly_chart(fig_seg, use_container_width=True)

with c2:
    agg_map = {"restaurant_name": "count"}
    if "aggregate_rating" in seg_df.columns:
        agg_map["aggregate_rating"] = "mean"
    if "votes" in seg_df.columns:
        agg_map["votes"] = "median"
    if "price_range" in seg_df.columns:
        agg_map["price_range"] = "mean"
    seg_summary = seg_df.groupby("business_segment").agg(agg_map).rename(columns={"restaurant_name": "outlets"}).round(2).reset_index()
    st.markdown("#### Segment Metrics Summary")
    st.dataframe(seg_summary, use_container_width=True, height=320)

st.markdown("### 2. Unsupervised K-Means Clustering (Scikit-learn)")
k_clusters = st.slider("Number of Clusters (k)", min_value=2, max_value=6, value=4)
clustered_df, cluster_summary, features_used, explanation = perform_kmeans_segmentation(filtered_df, n_clusters=k_clusters)

if clustered_df.empty:
    st.info(explanation)
else:
    st.info(explanation)
    cl1, cl2 = st.columns([1.3, 1])
    with cl1:
        st.plotly_chart(plot_clusters_scatter(clustered_df), use_container_width=True)
    with cl2:
        st.markdown("#### Cluster Centroids & Profiles")
        st.dataframe(cluster_summary, use_container_width=True, height=340)

    sel_cluster = st.selectbox("Inspect Restaurants in Cluster", sorted(clustered_df["cluster_label"].unique().tolist()))
    cols = [c for c in ("restaurant_name", "city", "cuisines", "aggregate_rating", "votes", "price_range", "avg_cost_for_two") if c in clustered_df.columns]
    st.dataframe(clustered_df[clustered_df["cluster_label"] == sel_cluster][cols].head(50), use_container_width=True)
