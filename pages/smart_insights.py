"""Module 8: Smart Insights Engine, Ask-Your-Data Chatbot, Competitor Intelligence & Storytelling."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.insights_engine import answer_data_question, generate_smart_insights
from utils.ui_components import render_global_filters, render_top_navbar
from utils.visualizations import DARK_LAYOUT, PALETTE, plot_city_counts, plot_top_cuisines
from utils.analytics import get_city_summary, get_cuisine_summary


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
report = st.session_state.get("cleaning_report")

render_top_navbar("Smart Insights & AI Assistant", filtered_count=len(filtered_df))

if filtered_df.empty:
    st.warning("No restaurants match the active filters.")
    st.stop()

tab_insights, tab_chat, tab_comp, tab_story = st.tabs([
    "Smart Insights Engine",
    "Ask Your Data (Chatbot)",
    "Competitor Intelligence",
    "Automated Data Storytelling",
])

insights = generate_smart_insights(filtered_df, report)

with tab_insights:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Positive Market Signals")
        for item in insights["positive_insights"]:
            st.markdown(f'<div class="ds-insight ds-insight-pos">{item}</div>', unsafe_allow_html=True)

        st.markdown("#### Business Opportunities")
        for item in insights["business_opportunities"]:
            st.markdown(f'<div class="ds-insight ds-insight-opp">{item}</div>', unsafe_allow_html=True)

    with c2:
        st.markdown("#### Areas Requiring Improvement")
        if insights["improvement_areas"]:
            for item in insights["improvement_areas"]:
                st.markdown(f'<div class="ds-insight ds-insight-imp">{item}</div>', unsafe_allow_html=True)
        else:
            st.info("No major rating or engagement risk flags in the active subset.")

        st.markdown("#### Data Quality Warnings")
        if insights["data_quality_warnings"]:
            for item in insights["data_quality_warnings"]:
                st.markdown(f'<div class="ds-insight ds-insight-warn">{item}</div>', unsafe_allow_html=True)
        else:
            st.success("No data quality warnings triggered.")

with tab_chat:
    st.markdown("### Ask Your Data — Interactive Analytics Assistant")
    st.caption("Ask analytical questions in plain English. Every response is computed live from your active dataset.")

    if "ds_chat_history" not in st.session_state:
        st.session_state["ds_chat_history"] = [
            {
                "role": "assistant",
                "text": "Hello! Ask me anything about the active restaurant dataset (e.g., top cities, highest-rated cuisines, budget spots in a city, or delivery stats).",
                "df": None,
            }
        ]

    # Quick prompt chips
    q_cols = st.columns(3)
    sample_qs = [
        "Which city has the highest number of restaurants?",
        "Which cuisine has the highest average rating?",
        "Show budget restaurants",
    ]
    clicked_q = None
    for col, sq in zip(q_cols, sample_qs):
        with col:
            if st.button(sq, use_container_width=True):
                clicked_q = sq

    user_q = st.chat_input("Ask a question about your restaurant data...")
    active_q = clicked_q or user_q

    if active_q:
        st.session_state["ds_chat_history"].append({"role": "user", "text": active_q, "df": None})
        ans_text, ans_df = answer_data_question(filtered_df, active_q)
        st.session_state["ds_chat_history"].append({"role": "assistant", "text": ans_text, "df": ans_df})

    for msg in st.session_state["ds_chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])
            if msg.get("df") is not None and not msg["df"].empty:
                st.dataframe(msg["df"], use_container_width=True)

with tab_comp:
    st.markdown("### Competitor Intelligence Benchmark")
    if "restaurant_name" not in filtered_df.columns:
        st.warning("`restaurant_name` column is required for Competitor Intelligence.")
    else:
        # Build unique display labels so same-name outlets in different cities remain distinguishable
        comp_pool = filtered_df.copy()
        city_part = comp_pool["city"].astype(str) if "city" in comp_pool.columns else ""
        comp_pool["_label"] = comp_pool["restaurant_name"].astype(str) + " (" + city_part + ")"
        options = comp_pool["_label"].drop_duplicates().tolist()
        defaults = options[: min(3, len(options))]
        selected_labels = st.multiselect("Select 2 to 5 Restaurants to Compare", options, default=defaults, max_selections=5)

        if len(selected_labels) < 2:
            st.info("Select at least 2 restaurants to compare side-by-side.")
        else:
            sel_rows = comp_pool[comp_pool["_label"].isin(selected_labels)].drop_duplicates("_label")
            cols_show = [
                c for c in (
                    "restaurant_name", "city", "cuisines", "aggregate_rating",
                    "votes", "price_range", "avg_cost_for_two",
                    "has_online_delivery", "has_table_booking",
                )
                if c in sel_rows.columns
            ]
            st.dataframe(sel_rows[cols_show].reset_index(drop=True), use_container_width=True)

            cc1, cc2 = st.columns(2)
            with cc1:
                if "aggregate_rating" in sel_rows.columns:
                    fig_r = px.bar(
                        sel_rows,
                        x="_label",
                        y="aggregate_rating",
                        color="_label",
                        text="aggregate_rating",
                        color_discrete_sequence=PALETTE,
                        labels={"_label": "Restaurant", "aggregate_rating": "Rating"},
                    )
                    fig_r.update_traces(showlegend=False, textposition="outside")
                    fig_r.update_layout(**DARK_LAYOUT, title="Competitor Rating Comparison", height=360, yaxis_range=[0, 5.3])
                    st.plotly_chart(fig_r, use_container_width=True)
            with cc2:
                if "votes" in sel_rows.columns:
                    fig_v = px.bar(
                        sel_rows,
                        x="_label",
                        y="votes",
                        color="_label",
                        text="votes",
                        color_discrete_sequence=PALETTE,
                        labels={"_label": "Restaurant", "votes": "Customer Votes"},
                    )
                    fig_v.update_traces(showlegend=False, textposition="outside")
                    fig_v.update_layout(**DARK_LAYOUT, title="Competitor Customer Votes", height=360)
                    st.plotly_chart(fig_v, use_container_width=True)

with tab_story:
    st.markdown('<div class="ds-card">', unsafe_allow_html=True)
    st.markdown(insights["storytelling_narrative"])
    st.markdown("</div>", unsafe_allow_html=True)

    sc1, sc2 = st.columns(2)
    with sc1:
        city_df = get_city_summary(filtered_df)
        if not city_df.empty:
            st.plotly_chart(plot_city_counts(city_df, top_n=8), use_container_width=True)
    with sc2:
        cuisine_df = get_cuisine_summary(filtered_df, top_n=8)
        if not cuisine_df.empty:
            st.plotly_chart(plot_top_cuisines(cuisine_df, top_n=8), use_container_width=True)
