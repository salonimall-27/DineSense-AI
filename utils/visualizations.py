"""
Plotly & Static Matplotlib Visualizations for DineSense AI.

Provides dark-navy, cyan/purple/blue themed interactive Plotly figures for the
Streamlit UI as well as clean Matplotlib chart exports for PDF reports and PPTX slides.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


PALETTE = ["#06B6D4", "#8B5CF6", "#3B82F6", "#EC4899", "#10B981", "#F59E0B", "#6366F1", "#14B8A6"]

DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(15,23,42,0.45)",
    font=dict(family="Inter, Segoe UI, sans-serif", color="#E2E8F0", size=12),
    margin=dict(l=24, r=24, t=48, b=28),
    legend=dict(bgcolor="rgba(15,23,42,0.5)", bordercolor="rgba(148,163,184,0.2)", borderwidth=1),
)


def _apply_theme(fig: go.Figure, title: str = "", height: int = 390) -> go.Figure:
    fig.update_layout(**DARK_LAYOUT, title=dict(text=title, font=dict(size=15, color="#F8FAFC")), height=height)
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.12)", zerolinecolor="rgba(148,163,184,0.18)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.12)", zerolinecolor="rgba(148,163,184,0.18)")
    return fig


def plot_city_counts(city_df: pd.DataFrame, top_n: int = 12) -> go.Figure:
    data = city_df.head(top_n).sort_values("restaurant_count", ascending=True)
    fig = px.bar(
        data,
        x="restaurant_count",
        y="city",
        orientation="h",
        color="avg_rating",
        color_continuous_scale=["#3B82F6", "#8B5CF6", "#06B6D4"],
        text="restaurant_count",
        hover_data=["rated_count", "avg_rating", "online_delivery_pct"],
        labels={"restaurant_count": "Restaurants", "city": "City", "avg_rating": "Avg Rating"},
    )
    fig.update_traces(textposition="outside", marker_line_width=0)
    return _apply_theme(fig, f"Top {min(top_n, len(city_df))} Cities by Restaurant Count")


def plot_rating_distribution(df: pd.DataFrame, rated_only: bool = True) -> go.Figure:
    from utils.analytics import get_rated_subset

    target = get_rated_subset(df) if rated_only else df
    if target.empty or "aggregate_rating" not in target.columns:
        return _apply_theme(go.Figure(), "Rating Distribution (No Data)")

    fig = px.histogram(
        target,
        x="aggregate_rating",
        nbins=25,
        color_discrete_sequence=["#06B6D4"],
        labels={"aggregate_rating": "Aggregate Rating"},
    )
    fig.update_traces(marker_line_color="#0F172A", marker_line_width=1)
    subtitle = "Rated Restaurants Only (Excludes 0.0 / Unrated)" if rated_only else "All Restaurants"
    return _apply_theme(fig, f"Rating Distribution — {subtitle}")


def plot_rating_tiers(tier_df: pd.DataFrame) -> go.Figure:
    color_map = {
        "Excellent (4.5 - 5.0)": "#10B981",
        "Very Good (4.0 - 4.4)": "#06B6D4",
        "Good (3.5 - 3.9)": "#3B82F6",
        "Average (2.5 - 3.4)": "#F59E0B",
        "Poor (< 2.5)": "#EF4444",
        "Unrated (0.0 / Not Rated)": "#64748B",
    }
    fig = px.bar(
        tier_df,
        x="rating_tier",
        y="count",
        color="rating_tier",
        color_discrete_map=color_map,
        text="percentage",
        labels={"rating_tier": "Rating Category", "count": "Restaurants", "percentage": "Share (%)"},
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside", showlegend=False)
    return _apply_theme(fig, "Rating Tiers (Unrated Explicitly Separated)")


def plot_price_distribution(price_df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        price_df,
        x="price_label",
        y="restaurant_count",
        color="avg_rating",
        text="restaurant_count",
        color_continuous_scale=["#8B5CF6", "#3B82F6", "#06B6D4"],
        hover_data=["median_cost", "online_delivery_pct", "table_booking_pct"],
        labels={"price_label": "Price Category", "restaurant_count": "Restaurants", "avg_rating": "Avg Rating"},
    )
    fig.update_traces(textposition="outside")
    return _apply_theme(fig, "Price Range Distribution & Average Rating")


def plot_delivery_donut(df: pd.DataFrame) -> go.Figure:
    if "has_online_delivery" not in df.columns:
        return _apply_theme(go.Figure(), "Online Delivery Distribution (Unavailable)")
    counts = df["has_online_delivery"].value_counts().reset_index()
    counts.columns = ["Status", "Count"]
    fig = px.pie(
        counts,
        names="Status",
        values="Count",
        hole=0.58,
        color="Status",
        color_discrete_map={"Yes": "#06B6D4", "No": "#475569", "Unknown": "#8B5CF6"},
    )
    fig.update_traces(textinfo="percent+label", textfont_size=12)
    return _apply_theme(fig, "Online Delivery Availability")


def plot_service_by_price(price_df: pd.DataFrame) -> go.Figure:
    melted = price_df.melt(
        id_vars=["price_label"],
        value_vars=[c for c in ("online_delivery_pct", "table_booking_pct") if c in price_df.columns],
        var_name="Service",
        value_name="Availability (%)",
    )
    melted["Service"] = melted["Service"].map({
        "online_delivery_pct": "Online Delivery (%)",
        "table_booking_pct": "Table Booking (%)",
    })
    fig = px.bar(
        melted,
        x="price_label",
        y="Availability (%)",
        color="Service",
        barmode="group",
        color_discrete_sequence=["#06B6D4", "#8B5CF6"],
        text="Availability (%)",
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    return _apply_theme(fig, "Service Availability Across Price Tiers")


def plot_top_cuisines(cuisine_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    data = cuisine_df.head(top_n).sort_values("restaurant_count", ascending=True)
    fig = px.bar(
        data,
        x="restaurant_count",
        y="cuisine",
        orientation="h",
        color="avg_rating",
        color_continuous_scale=["#8B5CF6", "#3B82F6", "#06B6D4"],
        text="restaurant_count",
        hover_data=["share_pct", "avg_rating", "median_cost"],
        labels={"restaurant_count": "Restaurants", "cuisine": "Cuisine", "avg_rating": "Avg Rating"},
    )
    fig.update_traces(textposition="outside")
    return _apply_theme(fig, f"Top {min(top_n, len(cuisine_df))} Cuisines by Volume & Rating", height=max(380, min(top_n, 20) * 26))


def plot_rating_vs_votes(df: pd.DataFrame) -> go.Figure:
    from utils.analytics import get_rated_subset

    rated = get_rated_subset(df)
    if rated.empty or "votes" not in rated.columns:
        return _apply_theme(go.Figure(), "Rating vs Votes (Insufficient Data)")
    sample = rated.sample(min(len(rated), 2000), random_state=42) if len(rated) > 2000 else rated
    color_col = "price_range" if "price_range" in sample.columns and sample["price_range"].notna().any() else None
    fig = px.scatter(
        sample,
        x="aggregate_rating",
        y="votes",
        color=color_col,
        hover_name="restaurant_name" if "restaurant_name" in sample.columns else None,
        hover_data=[c for c in ("city", "cuisines", "avg_cost_for_two") if c in sample.columns],
        color_continuous_scale=["#06B6D4", "#3B82F6", "#8B5CF6", "#EC4899"],
        opacity=0.78,
        labels={"aggregate_rating": "Aggregate Rating", "votes": "Customer Votes", "price_range": "Price Tier"},
    )
    return _apply_theme(fig, "Customer Engagement: Aggregate Rating vs. Votes")


def plot_correlation_heatmap(corr_df: pd.DataFrame) -> go.Figure:
    fig = px.imshow(
        corr_df,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        aspect="auto",
    )
    return _apply_theme(fig, "Correlation Matrix (Rated Restaurants)", height=360)


def plot_clusters_scatter(clustered_df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        clustered_df,
        x="aggregate_rating",
        y="votes" if "votes" in clustered_df.columns else "price_range",
        color="cluster_label",
        hover_name="restaurant_name" if "restaurant_name" in clustered_df.columns else None,
        hover_data=[c for c in ("city", "cuisines", "price_range") if c in clustered_df.columns],
        color_discrete_sequence=PALETTE,
        opacity=0.82,
        labels={"aggregate_rating": "Aggregate Rating", "votes": "Votes", "cluster_label": "Cluster"},
    )
    return _apply_theme(fig, "K-Means Restaurant Clusters")


def export_static_charts_for_reports(df: pd.DataFrame, out_dir: str | Path) -> dict[str, Path]:
    """Generate high-DPI dark-themed Matplotlib PNG charts for PDF reports & PPTX slides."""
    from utils.analytics import get_city_summary, get_cuisine_summary, get_price_analysis, get_rated_subset

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    plt.rcParams.update({
        "figure.facecolor": "#0B1020",
        "axes.facecolor": "#111827",
        "axes.edgecolor": "#334155",
        "axes.labelcolor": "#E2E8F0",
        "text.color": "#F8FAFC",
        "xtick.color": "#CBD5E1",
        "ytick.color": "#CBD5E1",
        "grid.color": "#1E293B",
    })

    # 1. Top Cities
    city_df = get_city_summary(df).head(10)
    if not city_df.empty:
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        s = city_df.sort_values("restaurant_count")
        bars = ax.barh(s["city"], s["restaurant_count"], color="#06B6D4")
        ax.set_title("Top Cities by Restaurant Count", fontsize=13, fontweight="bold", pad=10)
        ax.set_xlabel("Number of Restaurants")
        ax.grid(axis="x", alpha=0.5)
        for bar in bars:
            w = bar.get_width()
            ax.text(w + max(s["restaurant_count"]) * 0.015, bar.get_y() + bar.get_height() / 2, f"{int(w)}", va="center", fontsize=9)
        fig.tight_layout()
        p = out / "top_cities.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        saved["top_cities"] = p

    # 2. Top Cuisines
    cuisine_df = get_cuisine_summary(df, top_n=10)
    if not cuisine_df.empty:
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        s = cuisine_df.sort_values("restaurant_count")
        bars = ax.barh(s["cuisine"], s["restaurant_count"], color="#8B5CF6")
        ax.set_title("Top 10 Cuisines by Presence", fontsize=13, fontweight="bold", pad=10)
        ax.set_xlabel("Number of Restaurants")
        ax.grid(axis="x", alpha=0.5)
        for bar in bars:
            w = bar.get_width()
            ax.text(w + max(s["restaurant_count"]) * 0.015, bar.get_y() + bar.get_height() / 2, f"{int(w)}", va="center", fontsize=9)
        fig.tight_layout()
        p = out / "top_cuisines.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        saved["top_cuisines"] = p

    # 3. Rating Distribution
    rated = get_rated_subset(df)
    if not rated.empty:
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        ax.hist(rated["aggregate_rating"], bins=20, color="#3B82F6", edgecolor="#0F172A")
        ax.set_title("Aggregate Rating Distribution (Rated Restaurants)", fontsize=13, fontweight="bold", pad=10)
        ax.set_xlabel("Aggregate Rating")
        ax.set_ylabel("Frequency")
        ax.grid(axis="y", alpha=0.5)
        fig.tight_layout()
        p = out / "rating_dist.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        saved["rating_dist"] = p

    # 4. Price Tier vs Avg Rating
    price_df = get_price_analysis(df)
    if not price_df.empty:
        fig, ax1 = plt.subplots(figsize=(7.2, 4.0))
        x = np.arange(len(price_df))
        ax1.bar(x, price_df["restaurant_count"], width=0.52, color="#06B6D4", alpha=0.85, label="Count")
        ax1.set_xticks(x)
        ax1.set_xticklabels(price_df["price_label"], rotation=12)
        ax1.set_ylabel("Restaurant Count")
        ax1.set_title("Price Tiers: Volume & Average Rating", fontsize=13, fontweight="bold", pad=10)
        ax2 = ax1.twinx()
        ax2.plot(x, price_df["avg_rating"], color="#F59E0B", marker="o", linewidth=2.4, label="Avg Rating")
        ax2.set_ylabel("Avg Rating (1-5)", color="#F59E0B")
        ax2.set_ylim(0, 5.2)
        fig.tight_layout()
        p = out / "price_analysis.png"
        fig.savefig(p, dpi=160)
        plt.close(fig)
        saved["price_analysis"] = p

    return saved
