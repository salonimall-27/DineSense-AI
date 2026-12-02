"""
Shared UI Components, Session State Manager & Styling Helpers for DineSense AI.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw
import streamlit as st

from utils.analytics import compute_kpis, get_cuisine_summary
from utils.data_cleaning import CleaningReport, clean_restaurant_data
from utils.data_loader import load_default_dataset, load_uploaded_dataset
from utils.database import sync_dataframe_to_sqlite


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "database" / "restaurants.db"
ASSETS_DIR = PROJECT_ROOT / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"


def ensure_logo() -> Path:
    """Create a crisp vector-style PNG logo for DineSense AI if not already present."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if LOGO_PATH.exists():
        return LOGO_PATH

    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer gradient-feel rounded badge
    draw.rounded_rectangle([8, 8, size - 8, size - 8], radius=52, fill=(11, 16, 32, 255), outline=(6, 182, 212, 255), width=6)
    draw.rounded_rectangle([22, 22, size - 22, size - 22], radius=40, outline=(139, 92, 246, 180), width=3)

    # Stylized analytics bars + fork/plate arc
    draw.arc([54, 52, 202, 200], start=200, end=340, fill=(34, 211, 238, 255), width=10)
    bar_specs = [
        (68, 138, 92, 188, (59, 130, 246, 255)),
        (104, 112, 128, 188, (6, 182, 212, 255)),
        (140, 88, 164, 188, (139, 92, 246, 255)),
        (176, 122, 200, 188, (236, 72, 153, 255)),
    ]
    for x1, y1, x2, y2, col in bar_specs:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=6, fill=col)

    img.save(LOGO_PATH)
    return LOGO_PATH


def inject_custom_css() -> None:
    """Load assets/styles.css into Streamlit."""
    css_path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def initialize_data_state() -> None:
    """Ensure raw/cleaned DataFrames and SQLite DB are initialized in session_state."""
    ensure_logo()
    if "cleaned_df" in st.session_state and "cleaning_report" in st.session_state:
        return

    loaded = load_default_dataset(PROJECT_ROOT)
    cleaned_df, report = clean_restaurant_data(loaded.mapped_df)
    sync_dataframe_to_sqlite(
        cleaned_df,
        DB_PATH,
        source_name=loaded.source_name,
        quality_score=report.quality_score,
        is_demo_data=loaded.is_demo_data,
    )

    st.session_state["loaded_dataset"] = loaded
    st.session_state["cleaned_df"] = cleaned_df
    st.session_state["cleaning_report"] = report


def process_uploaded_file(uploaded_file) -> None:
    """Process an uploaded CSV/Excel file and update session state + SQLite."""
    file_bytes = uploaded_file.getvalue()
    loaded = load_uploaded_dataset(file_bytes, uploaded_file.name)
    cleaned_df, report = clean_restaurant_data(loaded.mapped_df)
    sync_dataframe_to_sqlite(
        cleaned_df,
        DB_PATH,
        source_name=loaded.source_name,
        quality_score=report.quality_score,
        is_demo_data=False,
    )
    st.session_state["loaded_dataset"] = loaded
    st.session_state["cleaned_df"] = cleaned_df
    st.session_state["cleaning_report"] = report
    # Reset filter state when dataset changes
    for k in list(st.session_state.keys()):
        if str(k).startswith("global_filter_"):
            del st.session_state[k]


def reset_to_default_dataset() -> None:
    """Reload the default workspace/demonstration dataset."""
    for k in ("loaded_dataset", "cleaned_df", "cleaning_report"):
        st.session_state.pop(k, None)
    initialize_data_state()


def render_top_navbar(page_title: str, filtered_count: int | None = None) -> None:
    """Render the SaaS top navigation bar with live dataset status badge."""
    loaded = st.session_state.get("loaded_dataset")
    cleaned_df = st.session_state.get("cleaned_df", pd.DataFrame())
    report: CleaningReport | None = st.session_state.get("cleaning_report")

    total_rows = len(cleaned_df)
    shown_rows = filtered_count if filtered_count is not None else total_rows
    is_demo = bool(loaded.is_demo_data) if loaded else False
    source_name = loaded.source_name if loaded else "Dataset"
    q_score = f"{report.quality_score}/100" if report else "N/A"

    badge_cls = "ds-badge ds-badge-demo" if is_demo else "ds-badge"
    badge_txt = f"DEMO DATA: {source_name}" if is_demo else f"LIVE DATA: {source_name}"

    st.markdown(
        f"""
        <div class="ds-topbar">
            <div>
                <div class="ds-brand-title">DineSense AI &nbsp;·&nbsp; {page_title}</div>
                <div class="ds-brand-sub">Turning Restaurant Data Into Smarter Business Decisions</div>
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center;">
                <span class="{badge_cls}">● {badge_txt}</span>
                <span class="ds-badge">Rows: {shown_rows:,} / {total_rows:,}</span>
                <span class="ds-badge">Quality Score: {q_score}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if is_demo:
        st.info(
            "**Demonstration Mode:** No user CSV was found in `data/raw/`, so DineSense AI loaded its "
            "built-in **Demonstration Dataset** (`demo_restaurants.csv`). Upload your real restaurant CSV/Excel "
            "in the sidebar or **Data Upload & Quality Center** anytime."
        )


def render_kpi_cards(df: pd.DataFrame) -> dict:
    """Render the 7 executive KPI cards dynamically from the active DataFrame."""
    kpis = compute_kpis(df)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Total Restaurants</div>
                <div class="ds-kpi-value">{kpis['total_restaurants']:,}</div>
                <div class="ds-kpi-sub">{kpis['rated_count']:,} rated · {kpis['unrated_count']:,} unrated</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Total Cities</div>
                <div class="ds-kpi-value">{kpis['total_cities']:,}</div>
                <div class="ds-kpi-sub">Active geographic markets</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Total Cuisines</div>
                <div class="ds-kpi-value">{kpis['total_cuisines']:,}</div>
                <div class="ds-kpi-sub">Distinct culinary categories</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c4:
        avg_r = f"{kpis['avg_rating']:.2f} / 5.0" if kpis["avg_rating"] is not None else "N/A"
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Average Rating</div>
                <div class="ds-kpi-value">{avg_r}</div>
                <div class="ds-kpi-sub">Rated establishments only</div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    c5, c6, c7, c8 = st.columns(4)
    with c5:
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Total Customer Votes</div>
                <div class="ds-kpi-value">{kpis['total_votes']:,}</div>
                <div class="ds-kpi-sub">Cumulative engagement</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c6:
        deliv = f"{kpis['online_delivery_pct']:.1f}%" if kpis["online_delivery_pct"] is not None else "N/A"
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Online Delivery</div>
                <div class="ds-kpi-value">{deliv}</div>
                <div class="ds-kpi-sub">Restaurants offering delivery</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c7:
        table = f"{kpis['table_booking_pct']:.1f}%" if kpis["table_booking_pct"] is not None else "N/A"
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Table Booking</div>
                <div class="ds-kpi-value">{table}</div>
                <div class="ds-kpi-sub">Restaurants offering reservations</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c8:
        med_c = f"{kpis['median_cost']:,.0f}" if kpis["median_cost"] is not None else "N/A"
        st.markdown(
            f"""<div class="ds-kpi">
                <div class="ds-kpi-label">Median Cost (For 2)</div>
                <div class="ds-kpi-value">{med_c}</div>
                <div class="ds-kpi-sub">Across reported currencies</div>
            </div>""",
            unsafe_allow_html=True,
        )
    return kpis


def render_global_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render interactive sidebar filters and return the filtered DataFrame."""
    filtered = df.copy()
    st.sidebar.markdown("### Global Interactive Filters")

    if "country" in filtered.columns and filtered["country"].nunique() > 1:
        countries = sorted(filtered["country"].dropna().unique().tolist())
        sel_countries = st.sidebar.multiselect("Country", countries, key="global_filter_country")
        if sel_countries:
            filtered = filtered[filtered["country"].isin(sel_countries)]

    if "city" in filtered.columns:
        cities = sorted(filtered["city"].dropna().unique().tolist())
        sel_cities = st.sidebar.multiselect("City", cities, key="global_filter_city")
        if sel_cities:
            filtered = filtered[filtered["city"].isin(sel_cities)]

    if "cuisines" in filtered.columns:
        cuisine_df = get_cuisine_summary(filtered, top_n=40)
        cuisine_opts = cuisine_df["cuisine"].tolist() if not cuisine_df.empty else []
        sel_cuisines = st.sidebar.multiselect("Cuisine", cuisine_opts, key="global_filter_cuisine")
        if sel_cuisines:
            pattern = "|".join([c.replace("+", "\\+").replace("(", "\\(").replace(")", "\\)") for c in sel_cuisines])
            filtered = filtered[filtered["cuisines"].fillna("").str.contains(pattern, case=False, regex=True)]

    if "aggregate_rating" in filtered.columns and filtered["aggregate_rating"].notna().any():
        min_r, max_r = st.sidebar.slider(
            "Aggregate Rating Range",
            min_value=0.0,
            max_value=5.0,
            value=(0.0, 5.0),
            step=0.1,
            key="global_filter_rating",
        )
        filtered = filtered[
            filtered["aggregate_rating"].isna()
            | ((filtered["aggregate_rating"] >= min_r) & (filtered["aggregate_rating"] <= max_r))
        ]

    if "price_range" in filtered.columns and filtered["price_range"].notna().any():
        tiers = sorted([int(x) for x in filtered["price_range"].dropna().unique().tolist()])
        sel_tiers = st.sidebar.multiselect("Price Range (1=Budget, 4=Premium)", tiers, key="global_filter_price")
        if sel_tiers:
            filtered = filtered[filtered["price_range"].isin(sel_tiers)]

    if "has_online_delivery" in filtered.columns:
        deliv_opt = st.sidebar.selectbox("Online Delivery", ["All", "Yes", "No"], key="global_filter_delivery")
        if deliv_opt != "All":
            filtered = filtered[filtered["has_online_delivery"] == deliv_opt]

    if "has_table_booking" in filtered.columns:
        book_opt = st.sidebar.selectbox("Table Booking", ["All", "Yes", "No"], key="global_filter_booking")
        if book_opt != "All":
            filtered = filtered[filtered["has_table_booking"] == book_opt]

    return filtered
