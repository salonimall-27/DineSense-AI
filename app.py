"""
DineSense AI — Restaurant Intelligence & Business Analytics Platform
Main Streamlit Entrypoint with Navigation & Dataset Management.
"""

from __future__ import annotations

import streamlit as st

from utils.ui_components import (
    LOGO_PATH,
    ensure_logo,
    initialize_data_state,
    inject_custom_css,
    process_uploaded_file,
    reset_to_default_dataset,
)

ensure_logo()
st.set_page_config(
    page_title="DineSense AI | Restaurant Intelligence Platform",
    page_icon=str(LOGO_PATH),
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()
initialize_data_state()

# Define 14 structured pages using Streamlit's native st.navigation
pages = {
    "Core Intelligence": [
        st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("pages/dashboard.py", title="Executive Dashboard", icon=":material/analytics:"),
        st.Page("pages/restaurant_explorer.py", title="Restaurant Explorer", icon=":material/restaurant:"),
        st.Page("pages/geographic_analysis.py", title="Geographic Intelligence", icon=":material/public:"),
    ],
    "Deep-Dive Analytics": [
        st.Page("pages/cuisine_analysis.py", title="Cuisine Intelligence", icon=":material/lunch_dining:"),
        st.Page("pages/customer_insights.py", title="Ratings & Engagement", icon=":material/star:"),
        st.Page("pages/pricing_analysis.py", title="Pricing & Services", icon=":material/payments:"),
        st.Page("pages/city_comparison.py", title="City Comparison", icon=":material/location_city:"),
        st.Page("pages/segmentation.py", title="Segmentation & Clustering", icon=":material/hub:"),
    ],
    "AI, Data & Exports": [
        st.Page("pages/smart_insights.py", title="Smart Insights & Chatbot", icon=":material/psychology:"),
        st.Page("pages/data_quality.py", title="Data Upload & Quality", icon=":material/verified:"),
        st.Page("pages/sql_analytics.py", title="SQL Analytics", icon=":material/database:"),
        st.Page("pages/report_generator.py", title="Report Generator", icon=":material/description:"),
        st.Page("pages/about.py", title="About Project", icon=":material/info:"),
    ],
}

with st.sidebar:
    col_l, col_r = st.columns([1, 3])
    with col_l:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=48)
    with col_r:
        st.markdown(
            "<div style='font-weight:800;font-size:1.1rem;color:#38BDF8;padding-top:4px;'>DineSense AI</div>"
            "<div style='font-size:0.72rem;color:#94A3B8;'>Restaurant BI Platform</div>",
            unsafe_allow_html=True,
        )
    st.divider()

nav = st.navigation(pages)

with st.sidebar:
    st.divider()
    st.markdown("### Quick Dataset Upload")
    uploaded = st.file_uploader(
        "Upload CSV or Excel",
        type=["csv", "xlsx", "xls"],
        key="sidebar_uploader",
        help="Upload a restaurant CSV/Excel file to analyze real data across all modules.",
    )
    if uploaded is not None:
        file_sig = f"{uploaded.name}:{uploaded.size}"
        if st.session_state.get("last_uploaded_sig") != file_sig:
            with st.spinner("Ingesting, cleaning & syncing to SQLite..."):
                try:
                    process_uploaded_file(uploaded)
                    st.session_state["last_uploaded_sig"] = file_sig
                    st.success(f"Loaded `{uploaded.name}`!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Upload failed: {exc}")

    loaded = st.session_state.get("loaded_dataset")
    if loaded and not loaded.is_demo_data:
        if st.button("Reset to Default Dataset", use_container_width=True):
            st.session_state.pop("last_uploaded_sig", None)
            reset_to_default_dataset()
            st.rerun()

nav.run()
