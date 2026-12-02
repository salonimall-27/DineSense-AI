"""Module 12: SQL Analytics (SQLite Query Engine & Viewer)."""

from __future__ import annotations

import streamlit as st

from utils.database import PREBUILT_SQL_QUERIES, execute_read_query, get_analysis_history
from utils.report_utils import export_csv_bytes
from utils.ui_components import DB_PATH, render_top_navbar


render_top_navbar("SQL Analytics (SQLite)")

st.markdown("### Prebuilt Analytical SQL Queries")
query_name = st.selectbox("Choose an analytical SQL query", list(PREBUILT_SQL_QUERIES.keys()))
q_meta = PREBUILT_SQL_QUERIES[query_name]
st.caption(q_meta["description"])

sql_input = st.text_area("SQL Query Editor (Read-Only SELECT / WITH)", value=q_meta["sql"], height=210)

col_run, col_info = st.columns([1, 3])
with col_run:
    run_clicked = st.button("Execute SQL Query", type="primary", use_container_width=True)
with col_info:
    st.caption("Connected to `database/restaurants.db` · Tables: `restaurants`, `restaurant_cuisines`, `analysis_history`")

try:
    result_df = execute_read_query(DB_PATH, sql_input)
    st.success(f"Query executed successfully — returned **{len(result_df):,}** row(s).")
    st.dataframe(result_df, use_container_width=True, height=360)
    if not result_df.empty:
        st.download_button(
            "Download Query Results (CSV)",
            data=export_csv_bytes(result_df),
            file_name="sql_query_results.csv",
            mime="text/csv",
        )
except Exception as exc:
    st.error(f"SQL Error: {exc}")

st.markdown("### SQLite Analysis History Log")
hist_df = get_analysis_history(DB_PATH, limit=15)
if not hist_df.empty:
    st.dataframe(hist_df, use_container_width=True)
else:
    st.info("No history records found yet.")
