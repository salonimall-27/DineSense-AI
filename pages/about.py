"""Module 14: About Project."""

from __future__ import annotations

import streamlit as st

from utils.ui_components import render_top_navbar


render_top_navbar("About Project")

st.markdown(
    """
    <div class="ds-hero">
        <h2 style="margin-top:0;color:#38BDF8;">DineSense AI – Restaurant Intelligence &amp; Business Analytics Platform</h2>
        <p style="color:#CBD5E1;font-size:1.0rem;">
            <strong>Tagline:</strong> Turning Restaurant Data Into Smarter Business Decisions.<br/>
            Final-Year B.Tech Major Project designed as a production-style Business Intelligence SaaS platform.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        <div class="ds-card">
            <h4 style="color:#38BDF8;">Problem Statement &amp; Objectives</h4>
            <p style="color:#CBD5E1;font-size:0.9rem;line-height:1.55;">
                Hospitality founders, franchise analysts, and food-delivery aggregators often struggle with fragmented,
                inconsistent restaurant directory records containing unrated entries, invalid GPS coordinates, and
                multi-value cuisine strings. DineSense AI unifies ingestion, automated data quality scoring, SQLite
                storage, interactive visual BI, and evidence-backed decision insights into a single workflow.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="ds-card">
            <h4 style="color:#A78BFA;">Data Analysis Workflow</h4>
            <ol style="color:#CBD5E1;font-size:0.9rem;line-height:1.6;">
                <li><strong>Ingestion &amp; Schema Mapping:</strong> Auto-detects CSV/Excel columns and aliases.</li>
                <li><strong>Cleaning &amp; Validation:</strong> Deduplication, unrated (0.0) isolation, coordinate checks, IQR outliers.</li>
                <li><strong>SQLite Persistence:</strong> Normalized tables &amp; run history logged in <code>database/restaurants.db</code>.</li>
                <li><strong>Visual &amp; ML Analytics:</strong> Plotly, Folium/PyDeck maps, K-Means segmentation.</li>
                <li><strong>Insights &amp; Exports:</strong> Rule-based insights, Ask-Your-Data chatbot, PDF/Excel/CSV reports.</li>
            </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        """
        <div class="ds-card">
            <h4 style="color:#10B981;">System Architecture &amp; Tech Stack</h4>
            <ul style="color:#CBD5E1;font-size:0.9rem;line-height:1.6;">
                <li><strong>Frontend:</strong> Streamlit multipage app + custom dark-navy glassmorphism CSS.</li>
                <li><strong>Data &amp; ML:</strong> Python, Pandas, NumPy, Scikit-learn (StandardScaler + KMeans).</li>
                <li><strong>Visualization:</strong> Plotly, Folium, PyDeck, Matplotlib, Seaborn.</li>
                <li><strong>Database &amp; Exports:</strong> SQLite3, ReportLab (PDF), OpenPyXL (Excel).</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="ds-card">
            <h4 style="color:#F59E0B;">Limitations &amp; Future Scope</h4>
            <ul style="color:#CBD5E1;font-size:0.9rem;line-height:1.6;">
                <li><strong>Current Limitations:</strong> Cross-sectional snapshot without timestamps (so time-series demand forecasting is intentionally omitted); multi-currency raw costs require within-city comparison.</li>
                <li><strong>Future Scope:</strong> Live POS/aggregator API connectors, NLP sentiment analysis on full text reviews, and geospatial catchment-area demand modeling.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
