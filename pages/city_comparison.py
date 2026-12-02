"""Module 9: City Comparison."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.analytics import get_city_summary
from utils.ui_components import render_top_navbar
from utils.visualizations import DARK_LAYOUT, PALETTE


df = st.session_state["cleaned_df"]
render_top_navbar("City Comparison", filtered_count=len(df))

if "city" not in df.columns or df.empty:
    st.warning("City data is unavailable.")
    st.stop()

city_df = get_city_summary(df)
if len(city_df) < 2:
    st.info("At least 2 cities are required for city-to-city comparison.")
    st.stop()

default_cities = city_df["city"].head(3).tolist()
selected_cities = st.multiselect(
    "Select 2 or more cities to compare",
    options=city_df["city"].tolist(),
    default=default_cities,
)

if len(selected_cities) < 2:
    st.info("Please select at least 2 cities above.")
    st.stop()

comp = city_df[city_df["city"].isin(selected_cities)].copy()

# Side-by-side comparison cards
cols = st.columns(min(4, len(comp)))
for idx, (_, row) in enumerate(comp.iterrows()):
    with cols[idx % len(cols)]:
        avg_r = f"{row['avg_rating']:.2f}" if pd.notna(row["avg_rating"]) else "N/A"
        med_c = f"{row['median_cost']:,.0f}" if pd.notna(row["median_cost"]) else "N/A"
        deliv = f"{row['online_delivery_pct']:.1f}%" if pd.notna(row["online_delivery_pct"]) else "N/A"
        book = f"{row['table_booking_pct']:.1f}%" if pd.notna(row["table_booking_pct"]) else "N/A"
        st.markdown(
            f"""
            <div class="ds-card">
                <div style="font-size:1.1rem;font-weight:800;color:#38BDF8;margin-bottom:8px;">{row['city']}</div>
                <div style="font-size:0.86rem;color:#E2E8F0;line-height:1.7;">
                    <strong>Restaurants:</strong> {int(row['restaurant_count']):,}<br/>
                    <strong>Avg Rating:</strong> {avg_r} / 5.0<br/>
                    <strong>Median Cost (2):</strong> {med_c}<br/>
                    <strong>Top Cuisine:</strong> {row['top_cuisine']}<br/>
                    <strong>Online Delivery:</strong> {deliv}<br/>
                    <strong>Table Booking:</strong> {book}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

c1, c2 = st.columns(2)
with c1:
    fig_cnt = px.bar(
        comp,
        x="city",
        y="restaurant_count",
        color="city",
        text="restaurant_count",
        color_discrete_sequence=PALETTE,
        labels={"city": "City", "restaurant_count": "Restaurants"},
    )
    fig_cnt.update_traces(textposition="outside", showlegend=False)
    fig_cnt.update_layout(**DARK_LAYOUT, title="Restaurant Count Comparison", height=380)
    st.plotly_chart(fig_cnt, use_container_width=True)

with c2:
    fig_rat = px.bar(
        comp,
        x="city",
        y="avg_rating",
        color="city",
        text="avg_rating",
        color_discrete_sequence=PALETTE,
        labels={"city": "City", "avg_rating": "Average Rating"},
    )
    fig_rat.update_traces(texttemplate="%{text:.2f}", textposition="outside", showlegend=False)
    fig_rat.update_layout(**DARK_LAYOUT, title="Average Rating Comparison", height=380, yaxis_range=[0, 5.2])
    st.plotly_chart(fig_rat, use_container_width=True)

melted = comp.melt(
    id_vars=["city"],
    value_vars=[c for c in ("online_delivery_pct", "table_booking_pct") if c in comp.columns],
    var_name="Service",
    value_name="Availability (%)",
)
melted["Service"] = melted["Service"].map({
    "online_delivery_pct": "Online Delivery (%)",
    "table_booking_pct": "Table Booking (%)",
})
fig_srv = px.bar(
    melted,
    x="city",
    y="Availability (%)",
    color="Service",
    barmode="group",
    color_discrete_sequence=["#06B6D4", "#8B5CF6"],
    text="Availability (%)",
)
fig_srv.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
fig_srv.update_layout(**DARK_LAYOUT, title="Service Availability Benchmark Across Selected Cities", height=380)
st.plotly_chart(fig_srv, use_container_width=True)

st.markdown("### Detailed City Benchmark Table")
st.dataframe(comp, use_container_width=True)
