"""Module 3: Restaurant Explorer."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.analytics import get_cuisine_summary
from utils.ui_components import render_top_navbar


df = st.session_state["cleaned_df"]
render_top_navbar("Restaurant Explorer", filtered_count=len(df))

if df.empty:
    st.warning("Dataset is empty.")
    st.stop()

st.markdown("### Search & Filter Restaurants")
f1, f2, f3, f4 = st.columns([1.6, 1, 1, 1])
with f1:
    search_q = st.text_input("Search by Restaurant Name or Locality", placeholder="e.g., Bistro, Indiranagar...")
with f2:
    cities = ["All"] + sorted(df["city"].dropna().unique().tolist()) if "city" in df.columns else ["All"]
    sel_city = st.selectbox("City", cities)
with f3:
    cuisine_df = get_cuisine_summary(df, top_n=50)
    cuisines_list = ["All"] + (cuisine_df["cuisine"].tolist() if not cuisine_df.empty else [])
    sel_cuisine = st.selectbox("Cuisine", cuisines_list)
with f4:
    deliv_filter = st.selectbox("Online Delivery", ["All", "Yes", "No"])

s1, s2, s3, s4 = st.columns([1, 1, 1, 1])
with s1:
    price_opts = sorted([int(x) for x in df["price_range"].dropna().unique().tolist()]) if "price_range" in df.columns else []
    sel_prices = st.multiselect("Price Tier (1-4)", price_opts)
with s2:
    min_rating = st.slider("Minimum Rating", 0.0, 5.0, 0.0, 0.1)
with s3:
    sort_options = [c for c in ("aggregate_rating", "votes", "avg_cost_for_two", "price_range", "restaurant_name") if c in df.columns]
    sort_by = st.selectbox("Sort By", sort_options or df.columns.tolist())
with s4:
    sort_order = st.radio("Order", ["Descending", "Ascending"], horizontal=True)

res = df.copy()
if search_q.strip():
    q = search_q.strip()
    mask = pd.Series(False, index=res.index)
    for col in ("restaurant_name", "locality", "address", "cuisines"):
        if col in res.columns:
            mask = mask | res[col].fillna("").str.contains(q, case=False, regex=False)
    res = res[mask]

if sel_city != "All" and "city" in res.columns:
    res = res[res["city"] == sel_city]

if sel_cuisine != "All" and "cuisines" in res.columns:
    res = res[res["cuisines"].fillna("").str.contains(sel_cuisine, case=False, regex=False)]

if deliv_filter != "All" and "has_online_delivery" in res.columns:
    res = res[res["has_online_delivery"] == deliv_filter]

if sel_prices and "price_range" in res.columns:
    res = res[res["price_range"].isin(sel_prices)]

if min_rating > 0 and "aggregate_rating" in res.columns:
    res = res[res["aggregate_rating"].fillna(0) >= min_rating]

if sort_by in res.columns:
    res = res.sort_values(sort_by, ascending=(sort_order == "Ascending"), na_position="last")

st.markdown(f"Showing **{len(res):,}** matching restaurants.")

if res.empty:
    st.info("No restaurants match your search criteria. Try clearing one or more filters.")
    st.stop()

view_mode = st.radio("Display Mode", ["Card View", "Table View"], horizontal=True)

if view_mode == "Table View":
    preferred = [
        "restaurant_name", "city", "locality", "cuisines", "price_range",
        "avg_cost_for_two", "currency", "aggregate_rating", "rating_text",
        "votes", "has_online_delivery", "has_table_booking", "address",
    ]
    show_cols = [c for c in preferred if c in res.columns]
    st.dataframe(res[show_cols].head(500), use_container_width=True, height=520)
else:
    max_cards = min(36, len(res))
    page_size = 12
    total_pages = max(1, (len(res) + page_size - 1) // page_size)
    page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
    start = (page_num - 1) * page_size
    subset = res.iloc[start:start + page_size]

    cols = st.columns(3)
    for idx, (_, row) in enumerate(subset.iterrows()):
        with cols[idx % 3]:
            name = row.get("restaurant_name", "Restaurant")
            city = row.get("city", "Unknown")
            locality = row.get("locality", "")
            cuisines = row.get("cuisines", "Not Specified")
            rating = row.get("aggregate_rating", None)
            rating_str = f"{rating:.1f} ★" if pd.notna(rating) and rating > 0 else "Not Rated"
            votes = int(row.get("votes", 0)) if pd.notna(row.get("votes")) else 0
            cost = row.get("avg_cost_for_two", None)
            curr = row.get("currency", "")
            cost_str = f"{cost:,.0f} {curr}" if pd.notna(cost) else "N/A"
            deliv = row.get("has_online_delivery", "N/A")
            book = row.get("has_table_booking", "N/A")
            price = int(row["price_range"]) if pd.notna(row.get("price_range")) else "N/A"

            st.markdown(
                f"""
                <div class="ds-rest-card">
                    <div style="display:flex;justify-content:space-between;align-items:start;gap:8px;">
                        <div style="font-weight:700;font-size:1.0rem;color:#F8FAFC;">{name}</div>
                        <span class="ds-pill" style="background:rgba(16,185,129,0.18);color:#6EE7B7;border-color:rgba(16,185,129,0.4);">{rating_str}</span>
                    </div>
                    <div style="font-size:0.8rem;color:#94A3B8;margin:4px 0 8px 0;">{locality}, {city}</div>
                    <div style="font-size:0.82rem;color:#CBD5E1;margin-bottom:8px;"><strong>Cuisines:</strong> {cuisines}</div>
                    <div style="font-size:0.78rem;color:#94A3B8;">
                        <span class="ds-pill">Tier {price}</span>
                        <span class="ds-pill">Votes: {votes:,}</span>
                        <span class="ds-pill">Cost/2: {cost_str}</span>
                    </div>
                    <div style="font-size:0.76rem;color:#94A3B8;margin-top:8px;">
                        Delivery: <strong>{deliv}</strong> &nbsp;·&nbsp; Table Booking: <strong>{book}</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
