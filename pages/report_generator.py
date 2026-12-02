"""Module 13: Report Generator (PDF, Excel & CSV Exports)."""

from __future__ import annotations

import streamlit as st

from utils.analytics import compute_kpis
from utils.report_utils import (
    export_csv_bytes,
    export_excel_bytes,
    generate_pdf_report_bytes,
)
from utils.ui_components import render_global_filters, render_top_navbar


df_all = st.session_state["cleaned_df"]
filtered_df = render_global_filters(df_all)
loaded = st.session_state["loaded_dataset"]
report = st.session_state.get("cleaning_report")

render_top_navbar("Report Generator", filtered_count=len(filtered_df))

if filtered_df.empty:
    st.warning("Active filtered dataset is empty. Relax filters to generate a report.")
    st.stop()

kpis = compute_kpis(filtered_df)

st.markdown(
    f"""
    <div class="ds-card">
        <h4 style="margin-top:0;color:#38BDF8;">Ready-to-Download Executive Reports</h4>
        <p style="color:#CBD5E1;font-size:0.92rem;">
            Exports are generated dynamically from the currently filtered dataset
            (<strong>{kpis['total_restaurants']:,}</strong> restaurants across <strong>{kpis['total_cities']:,}</strong> cities).
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("#### PDF Executive Report")
    st.caption("Includes KPIs, cleaning summary, city & cuisine tables, embedded charts, recommendations, and conclusion.")
    if st.button("Build PDF Report", type="primary", use_container_width=True):
        with st.spinner("Rendering charts & compiling PDF report..."):
            pdf_bytes = generate_pdf_report_bytes(
                filtered_df,
                source_name=loaded.source_name,
                is_demo_data=loaded.is_demo_data,
                cleaning_report=report,
            )
            st.session_state["cached_pdf_bytes"] = pdf_bytes
            st.success("PDF report compiled!")

    if "cached_pdf_bytes" in st.session_state:
        st.download_button(
            "Download PDF Report",
            data=st.session_state["cached_pdf_bytes"],
            file_name="DineSense_AI_Executive_Report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

with c2:
    st.markdown("#### Excel Multi-Sheet Workbook")
    st.caption("Contains Executive KPIs, City Summary, Top Cuisines, Price Analysis, and Filtered Restaurants.")
    excel_bytes = export_excel_bytes(filtered_df, cleaning_report=report)
    st.download_button(
        "Download Excel Workbook (.xlsx)",
        data=excel_bytes,
        file_name="DineSense_AI_Analytics.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

with c3:
    st.markdown("#### Cleaned CSV Export")
    st.caption("Exports the cleaned, standardized, and filtered dataset for downstream BI or ML tools.")
    st.download_button(
        "Download Filtered CSV",
        data=export_csv_bytes(filtered_df),
        file_name="DineSense_AI_Filtered_Data.csv",
        mime="text/csv",
        use_container_width=True,
    )
