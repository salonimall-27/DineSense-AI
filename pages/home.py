"""Module 1: Home / Landing Page for DineSense AI."""

from __future__ import annotations

import streamlit as st

from utils.analytics import compute_kpis, get_city_summary, get_cuisine_summary
from utils.ui_components import (
    LOGO_PATH,
    process_uploaded_file,
    render_top_navbar,
)
from utils.visualizations import plot_city_counts, plot_top_cuisines


render_top_navbar("Home")

df = st.session_state["cleaned_df"]
kpis = compute_kpis(df)

# Hero Section
hero_col1, hero_col2 = st.columns([1.5, 1])
with hero_col1:
    st.markdown(
        """
        <div class="ds-hero">
            <div style="font-size:0.8rem;font-weight:700;letter-spacing:0.12em;color:#22D3EE;text-transform:uppercase;margin-bottom:8px;">
                Restaurant Intelligence &amp; Business Analytics Platform
            </div>
            <h1>DineSense AI</h1>
            <p style="font-size:1.1rem;color:#CBD5E1;margin-bottom:16px;">
                <strong>Turning Restaurant Data Into Smarter Business Decisions.</strong><br/>
                An end-to-end SaaS business intelligence workspace for culinary market sizing,
                geographic clustering, customer engagement analysis, SQL querying, and automated executive reporting.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    btn_c1, btn_c2, btn_c3 = st.columns(3)
    with btn_c1:
        if st.button("Explore Dashboard →", type="primary", use_container_width=True):
            st.switch_page("pages/dashboard.py")
    with btn_c2:
        if st.button("Ask Your Data AI", use_container_width=True):
            st.switch_page("pages/smart_insights.py")
    with btn_c3:
        if st.button("Data Quality Center", use_container_width=True):
            st.switch_page("pages/data_quality.py")

with hero_col2:
    st.markdown('<div class="ds-card">', unsafe_allow_html=True)
    sub_l, sub_r = st.columns([1, 2.5])
    with sub_l:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=76)
    with sub_r:
        st.markdown("#### Quick Dataset Upload")
        st.caption("Supports Zomato-style CSV or Excel files with automatic column detection.")
    home_upload = st.file_uploader(
        "Drop CSV / Excel here",
        type=["csv", "xlsx", "xls"],
        key="home_uploader",
        label_visibility="collapsed",
    )
    if home_upload is not None:
        sig = f"{home_upload.name}:{home_upload.size}"
        if st.session_state.get("last_uploaded_sig") != sig:
            with st.spinner("Cleaning & indexing dataset..."):
                try:
                    process_uploaded_file(home_upload)
                    st.session_state["last_uploaded_sig"] = sig
                    st.success(f"Loaded `{home_upload.name}`!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not load file: {exc}")
    st.markdown(
        f"<div style='font-size:0.85rem;color:#94A3B8;margin-top:8px;'>"
        f"Active Snapshot: <strong style='color:#38BDF8;'>{kpis['total_restaurants']:,}</strong> restaurants · "
        f"<strong style='color:#A78BFA;'>{kpis['total_cities']:,}</strong> cities · "
        f"<strong style='color:#10B981;'>{kpis['total_cuisines']:,}</strong> cuisines</div>",
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

# Key Platform Features
st.markdown("### Platform Capabilities")
f1, f2, f3, f4 = st.columns(4)
features = [
    ("Executive BI & KPIs", "Real-time dynamic KPIs, city benchmarks, rating distributions, and multi-dimensional filtering."),
    ("Geo & Cuisine Intel", "Interactive Folium/PyDeck mapping with invalid-coordinate guards and exploded cuisine analytics."),
    ("Smart Insights & AI Chat", "Rule-based insight engine, Ask-Your-Data chatbot, competitor intelligence, and K-Means clustering."),
    ("SQL & Executive Exports", "Live SQLite query engine plus instant downloadable PDF, multi-sheet Excel, and clean CSV reports."),
]
for col, (title, desc) in zip([f1, f2, f3, f4], features):
    with col:
        st.markdown(
            f"""<div class="ds-card" style="min-height:140px;">
                <div style="font-weight:700;color:#38BDF8;margin-bottom:6px;">{title}</div>
                <div style="font-size:0.86rem;color:#CBD5E1;line-height:1.45;">{desc}</div>
            </div>""",
            unsafe_allow_html=True,
        )

# Preview Visualizations
st.markdown("### Live Dataset Pulse")
v1, v2 = st.columns(2)
with v1:
    city_df = get_city_summary(df)
    if not city_df.empty:
        st.plotly_chart(plot_city_counts(city_df, top_n=8), use_container_width=True)
with v2:
    cuisine_df = get_cuisine_summary(df, top_n=8)
    if not cuisine_df.empty:
        st.plotly_chart(plot_top_cuisines(cuisine_df, top_n=8), use_container_width=True)

# Technology Stack
st.markdown("### Technology Stack")
t1, t2, t3 = st.columns(3)
with t1:
    st.markdown(
        '<div class="ds-card"><strong>Frontend & Visualization</strong><br/>'
        '<span style="color:#94A3B8;font-size:0.88rem;">Streamlit · Custom Glassmorphism CSS · Plotly · Folium · PyDeck · Matplotlib · Seaborn</span></div>',
        unsafe_allow_html=True,
    )
with t2:
    st.markdown(
        '<div class="ds-card"><strong>Analytics & Machine Learning</strong><br/>'
        '<span style="color:#94A3B8;font-size:0.88rem;">Python · Pandas · NumPy · Scikit-learn (K-Means &amp; StandardScaler)</span></div>',
        unsafe_allow_html=True,
    )
with t3:
    st.markdown(
        '<div class="ds-card"><strong>Database & Reporting</strong><br/>'
        '<span style="color:#94A3B8;font-size:0.88rem;">SQLite3 · Analytical SQL · ReportLab (PDF) · OpenPyXL (Excel) · Pytest</span></div>',
        unsafe_allow_html=True,
    )
