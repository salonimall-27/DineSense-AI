"""Module 2: Executive Dashboard."""

from __future__ import annotations

import streamlit as st

from utils.analytics import (
    get_city_summary,
    get_cuisine_summary,
    get_price_analysis,
    get_rating_tier_breakdown,
)
from utils.ui_components import (
    render_global_filters,
    render_kpi_cards,
    render_top_navbar,
)
from utils.visualizations import (
    plot_city_counts,
    plot_delivery_donut,
    plot_price_distribution,
    plot_rating_distribution,
    plot_rating_tiers,
    plot_top_cuisines,
)


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)

render_top_navbar("Executive Dashboard", filtered_count=len(filtered_df))

if filtered_df.empty:
    st.warning("No restaurants match the current sidebar filter selection. Please relax one or more filters.")
    st.stop()

render_kpi_cards(filtered_df)
st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

# Row 1: City counts & Rating distribution
r1_c1, r1_c2 = st.columns(2)
with r1_c1:
    city_df = get_city_summary(filtered_df)
    if not city_df.empty:
        st.plotly_chart(plot_city_counts(city_df, top_n=12), use_container_width=True)
    else:
        st.info("City column unavailable in this dataset.")
with r1_c2:
    st.plotly_chart(plot_rating_distribution(filtered_df, rated_only=True), use_container_width=True)

# Row 2: Price range & Online delivery
r2_c1, r2_c2 = st.columns(2)
with r2_c1:
    price_df = get_price_analysis(filtered_df)
    if not price_df.empty:
        st.plotly_chart(plot_price_distribution(price_df), use_container_width=True)
    else:
        st.info("Price range data unavailable.")
with r2_c2:
    st.plotly_chart(plot_delivery_donut(filtered_df), use_container_width=True)

# Row 3: Top cuisines & Rating tiers comparison
r3_c1, r3_c2 = st.columns(2)
with r3_c1:
    cuisine_df = get_cuisine_summary(filtered_df, top_n=12)
    if not cuisine_df.empty:
        st.plotly_chart(plot_top_cuisines(cuisine_df, top_n=12), use_container_width=True)
    else:
        st.info("Cuisines column unavailable.")
with r3_c2:
    tier_df = get_rating_tier_breakdown(filtered_df)
    if not tier_df.empty:
        st.plotly_chart(plot_rating_tiers(tier_df), use_container_width=True)
