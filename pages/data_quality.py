"""Module 11: Data Upload & Data Quality Center."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_cleaning import CleaningReport
from utils.data_loader import LoadedDataset
from utils.report_utils import export_csv_bytes
from utils.ui_components import (
    process_uploaded_file,
    render_top_navbar,
    reset_to_default_dataset,
)


render_top_navbar("Data Upload & Quality Center")

loaded: LoadedDataset = st.session_state["loaded_dataset"]
cleaned_df: pd.DataFrame = st.session_state["cleaned_df"]
report: CleaningReport = st.session_state["cleaning_report"]

# Upload section
st.markdown("### Upload Dataset (CSV or Excel)")
u1, u2 = st.columns([2, 1])
with u1:
    uploaded = st.file_uploader(
        "Upload a restaurant dataset (.csv, .xlsx, .xls)",
        type=["csv", "xlsx", "xls"],
        key="dq_uploader",
    )
    if uploaded is not None:
        sig = f"{uploaded.name}:{uploaded.size}"
        if st.session_state.get("last_uploaded_sig") != sig:
            with st.spinner("Inspecting schema, cleaning data & updating SQLite..."):
                try:
                    process_uploaded_file(uploaded)
                    st.session_state["last_uploaded_sig"] = sig
                    st.success(f"Successfully loaded and cleaned `{uploaded.name}`.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Failed to parse uploaded file: {exc}")
with u2:
    st.markdown('<div class="ds-card">', unsafe_allow_html=True)
    st.markdown(f"**Active File:** `{loaded.source_name}`")
    st.markdown(f"**Mode:** {'Demonstration Data' if loaded.is_demo_data else 'User Dataset'}")
    if not loaded.is_demo_data:
        if st.button("Revert to Default Dataset", use_container_width=True):
            st.session_state.pop("last_uploaded_sig", None)
            reset_to_default_dataset()
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

if loaded.missing_recommended:
    st.warning(
        f"Missing recommended column(s): **{', '.join(loaded.missing_recommended)}**. "
        "DineSense AI adapts automatically and disables only charts requiring missing fields."
    )

# Quality KPIs
st.markdown("### Data Quality Scorecard")
q1, q2, q3, q4, q5 = st.columns(5)
metrics = [
    ("Quality Score", f"{report.quality_score}/100", f"Completeness {report.quality_breakdown.get('completeness', 0)}%"),
    ("Initial Rows", f"{report.initial_rows:,}", "Original raw records"),
    ("Cleaned Rows", f"{report.final_rows:,}", "Preserved in pipeline"),
    ("Duplicates Removed", f"{report.duplicates_removed:,}", "Exact & ID matches"),
    ("Invalid Coords", f"{report.invalid_coordinates_flagged:,}", "Excluded from maps only"),
]
for col, (lbl, val, sub) in zip([q1, q2, q3, q4, q5], metrics):
    with col:
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">{lbl}</div>
                <div class="ds-kpi-value">{val}</div>
                <div class="ds-kpi-sub">{sub}</div>
            </div>""",
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

# Schema Detection & Column Mapping
c1, c2 = st.columns(2)
with c1:
    st.markdown("#### Detected Column Mapping & Data Types")
    schema_rows = []
    for raw_col in loaded.raw_df.columns:
        mapped_name = loaded.column_mapping.get(str(raw_col), str(raw_col))
        dtype = str(cleaned_df[mapped_name].dtype) if mapped_name in cleaned_df.columns else str(loaded.raw_df[raw_col].dtype)
        schema_rows.append({
            "Original Column": str(raw_col),
            "Canonical Name": mapped_name,
            "Cleaned Dtype": dtype,
            "Missing Before": report.missing_before.get(str(raw_col), 0),
            "Missing After": report.missing_after.get(mapped_name, 0),
        })
    st.dataframe(pd.DataFrame(schema_rows), use_container_width=True, height=340)

with c2:
    st.markdown("#### Cleaning Summary & Outlier Audit")
    for act in report.actions_taken:
        st.markdown(f'<div class="ds-insight ds-insight-opp">✓ {act}</div>', unsafe_allow_html=True)

    if report.outliers_detected:
        out_df = pd.DataFrame([
            {"Metric": k, "IQR Outliers Flagged": v}
            for k, v in report.outliers_detected.items()
        ])
        fig = px.bar(
            out_df,
            x="Metric",
            y="IQR Outliers Flagged",
            color="Metric",
            color_discrete_sequence=["#06B6D4", "#8B5CF6"],
            template="plotly_dark",
        )
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.45)", height=220, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

# Dataset Preview & Download
tab_clean, tab_raw = st.tabs(["Cleaned Dataset Preview", "Original Raw Dataset (Preserved)"])
with tab_clean:
    st.dataframe(cleaned_df.head(100), use_container_width=True, height=340)
    st.download_button(
        "Download Cleaned Dataset (CSV)",
        data=export_csv_bytes(cleaned_df),
        file_name=f"cleaned_{loaded.source_name.rsplit('.', 1)[0]}.csv",
        mime="text/csv",
    )
with tab_raw:
    st.dataframe(loaded.raw_df.head(100), use_container_width=True, height=340)
