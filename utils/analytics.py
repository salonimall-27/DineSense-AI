"""
Core Analytical Engine for DineSense AI.

Computes dynamic KPIs, cuisine explosions, city performance rankings,
rating/votes engagement metrics, pricing & service comparisons, correlations,
rule-based restaurant segments, and optional K-Means clustering (Scikit-learn).
All results are derived strictly from the active dataset.
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd


def get_rated_subset(df: pd.DataFrame) -> pd.DataFrame:
    """Return only rated restaurants (excluding 0.0 / 'Not rated' records)."""
    if df.empty or "aggregate_rating" not in df.columns:
        return df.iloc[0:0].copy()
    if "is_rated" in df.columns:
        return df[df["is_rated"] & df["aggregate_rating"].notna()].copy()
    return df[df["aggregate_rating"].notna() & (df["aggregate_rating"] > 0)].copy()


def explode_cuisines(df: pd.DataFrame) -> pd.DataFrame:
    """Split comma-separated cuisines into one row per (restaurant, cuisine)."""
    if df.empty or "cuisines" not in df.columns:
        return pd.DataFrame()
    temp = df.copy()
    temp["cuisine_item"] = (
        temp["cuisines"]
        .fillna("Not Specified")
        .astype(str)
        .str.split(",")
    )
    exploded = temp.explode("cuisine_item")
    exploded["cuisine_item"] = exploded["cuisine_item"].astype(str).str.strip()
    exploded = exploded[
        (exploded["cuisine_item"] != "")
        & (exploded["cuisine_item"].str.lower() != "not specified")
    ]
    return exploded


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate executive KPIs dynamically from the filtered DataFrame."""
    total_restaurants = int(len(df))
    if total_restaurants == 0:
        return {
            "total_restaurants": 0,
            "total_cities": 0,
            "total_cuisines": 0,
            "avg_rating": None,
            "rated_count": 0,
            "unrated_count": 0,
            "total_votes": 0,
            "online_delivery_pct": None,
            "table_booking_pct": None,
            "median_cost": None,
        }

    total_cities = int(df["city"].nunique()) if "city" in df.columns else 0

    exploded = explode_cuisines(df)
    total_cuisines = int(exploded["cuisine_item"].nunique()) if not exploded.empty else 0

    rated_df = get_rated_subset(df)
    rated_count = int(len(rated_df))
    unrated_count = total_restaurants - rated_count
    avg_rating = round(float(rated_df["aggregate_rating"].mean()), 2) if rated_count > 0 else None

    total_votes = int(df["votes"].sum()) if "votes" in df.columns else 0

    online_pct: float | None = None
    if "has_online_delivery" in df.columns:
        online_pct = round(float((df["has_online_delivery"] == "Yes").mean() * 100.0), 1)

    table_pct: float | None = None
    if "has_table_booking" in df.columns:
        table_pct = round(float((df["has_table_booking"] == "Yes").mean() * 100.0), 1)

    median_cost: float | None = None
    if "avg_cost_for_two" in df.columns and df["avg_cost_for_two"].notna().any():
        median_cost = round(float(df["avg_cost_for_two"].median()), 1)

    return {
        "total_restaurants": total_restaurants,
        "total_cities": total_cities,
        "total_cuisines": total_cuisines,
        "avg_rating": avg_rating,
        "rated_count": rated_count,
        "unrated_count": unrated_count,
        "total_votes": total_votes,
        "online_delivery_pct": online_pct,
        "table_booking_pct": table_pct,
        "median_cost": median_cost,
    }


def get_city_summary(df: pd.DataFrame, min_count: int = 1) -> pd.DataFrame:
    """Aggregate restaurant metrics by city."""
    if df.empty or "city" not in df.columns:
        return pd.DataFrame()

    records: list[dict[str, Any]] = []
    for city, grp in df.groupby("city"):
        count = int(len(grp))
        if count < min_count:
            continue
        rated = get_rated_subset(grp)
        exp_cuisines = explode_cuisines(grp)
        top_cuisine = (
            str(exp_cuisines["cuisine_item"].value_counts().index[0])
            if not exp_cuisines.empty
            else "N/A"
        )
        records.append({
            "city": str(city),
            "restaurant_count": count,
            "rated_count": int(len(rated)),
            "avg_rating": round(float(rated["aggregate_rating"].mean()), 2) if not rated.empty else np.nan,
            "total_votes": int(grp["votes"].sum()) if "votes" in grp.columns else 0,
            "avg_votes": round(float(grp["votes"].mean()), 1) if "votes" in grp.columns else 0.0,
            "median_cost": round(float(grp["avg_cost_for_two"].median()), 1) if "avg_cost_for_two" in grp.columns and grp["avg_cost_for_two"].notna().any() else np.nan,
            "avg_cost": round(float(grp["avg_cost_for_two"].mean()), 1) if "avg_cost_for_two" in grp.columns and grp["avg_cost_for_two"].notna().any() else np.nan,
            "online_delivery_pct": round(float((grp["has_online_delivery"] == "Yes").mean() * 100.0), 1) if "has_online_delivery" in grp.columns else np.nan,
            "table_booking_pct": round(float((grp["has_table_booking"] == "Yes").mean() * 100.0), 1) if "has_table_booking" in grp.columns else np.nan,
            "unique_cuisines": int(exp_cuisines["cuisine_item"].nunique()) if not exp_cuisines.empty else 0,
            "top_cuisine": top_cuisine,
        })

    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records).sort_values("restaurant_count", ascending=False).reset_index(drop=True)


def get_cuisine_summary(df: pd.DataFrame, top_n: int | None = None, min_count: int = 1) -> pd.DataFrame:
    """Aggregate restaurant count, average rating, cost, and delivery share by cuisine."""
    exploded = explode_cuisines(df)
    if exploded.empty:
        return pd.DataFrame()

    total_restaurants = max(len(df), 1)
    records: list[dict[str, Any]] = []

    for cuisine, grp in exploded.groupby("cuisine_item"):
        count = int(len(grp))
        if count < min_count:
            continue
        rated = get_rated_subset(grp)
        records.append({
            "cuisine": str(cuisine),
            "restaurant_count": count,
            "share_pct": round((count / total_restaurants) * 100.0, 1),
            "rated_count": int(len(rated)),
            "avg_rating": round(float(rated["aggregate_rating"].mean()), 2) if not rated.empty else np.nan,
            "total_votes": int(grp["votes"].sum()) if "votes" in grp.columns else 0,
            "avg_votes": round(float(grp["votes"].mean()), 1) if "votes" in grp.columns else 0.0,
            "median_cost": round(float(grp["avg_cost_for_two"].median()), 1) if "avg_cost_for_two" in grp.columns and grp["avg_cost_for_two"].notna().any() else np.nan,
            "online_delivery_pct": round(float((grp["has_online_delivery"] == "Yes").mean() * 100.0), 1) if "has_online_delivery" in grp.columns else np.nan,
        })

    if not records:
        return pd.DataFrame()
    res = pd.DataFrame(records).sort_values("restaurant_count", ascending=False).reset_index(drop=True)
    if top_n is not None:
        return res.head(top_n).reset_index(drop=True)
    return res


def get_rating_tier_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Classify restaurants into explicit rating bands, separating Unrated from Poor."""
    if df.empty or "aggregate_rating" not in df.columns:
        return pd.DataFrame()

    def _classify(row: pd.Series) -> str:
        is_rated = bool(row["is_rated"]) if "is_rated" in row.index else (pd.notna(row["aggregate_rating"]) and row["aggregate_rating"] > 0)
        if not is_rated:
            return "Unrated (0.0 / Not Rated)"
        r = float(row["aggregate_rating"])
        if r >= 4.5:
            return "Excellent (4.5 - 5.0)"
        if r >= 4.0:
            return "Very Good (4.0 - 4.4)"
        if r >= 3.5:
            return "Good (3.5 - 3.9)"
        if r >= 2.5:
            return "Average (2.5 - 3.4)"
        return "Poor (< 2.5)"

    tier_order = [
        "Excellent (4.5 - 5.0)",
        "Very Good (4.0 - 4.4)",
        "Good (3.5 - 3.9)",
        "Average (2.5 - 3.4)",
        "Poor (< 2.5)",
        "Unrated (0.0 / Not Rated)",
    ]
    tiers = df.apply(_classify, axis=1)
    counts = tiers.value_counts().reindex(tier_order, fill_value=0)
    total = max(len(df), 1)
    return pd.DataFrame({
        "rating_tier": counts.index,
        "count": counts.values,
        "percentage": [round((c / total) * 100.0, 1) for c in counts.values],
    })


def get_price_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize restaurant performance and service availability by price tier (1-4)."""
    if df.empty or "price_range" not in df.columns or not df["price_range"].notna().any():
        return pd.DataFrame()

    tier_labels = {1: "Tier 1 (Budget)", 2: "Tier 2 (Moderate)", 3: "Tier 3 (Upscale)", 4: "Tier 4 (Premium)"}
    records: list[dict[str, Any]] = []

    valid = df[df["price_range"].notna()].copy()
    valid["price_range_int"] = valid["price_range"].astype(int)

    for tier, grp in valid.groupby("price_range_int"):
        rated = get_rated_subset(grp)
        records.append({
            "price_range": int(tier),
            "price_label": tier_labels.get(int(tier), f"Tier {tier}"),
            "restaurant_count": int(len(grp)),
            "avg_rating": round(float(rated["aggregate_rating"].mean()), 2) if not rated.empty else np.nan,
            "avg_votes": round(float(grp["votes"].mean()), 1) if "votes" in grp.columns else 0.0,
            "median_cost": round(float(grp["avg_cost_for_two"].median()), 1) if "avg_cost_for_two" in grp.columns and grp["avg_cost_for_two"].notna().any() else np.nan,
            "online_delivery_pct": round(float((grp["has_online_delivery"] == "Yes").mean() * 100.0), 1) if "has_online_delivery" in grp.columns else np.nan,
            "table_booking_pct": round(float((grp["has_table_booking"] == "Yes").mean() * 100.0), 1) if "has_table_booking" in grp.columns else np.nan,
        })

    return pd.DataFrame(records).sort_values("price_range").reset_index(drop=True)


def compute_correlations(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson correlation matrix across available numerical metrics (rated records)."""
    rated = get_rated_subset(df)
    if rated.empty:
        rated = df
    candidate_cols = [c for c in ("aggregate_rating", "votes", "price_range", "avg_cost_for_two") if c in rated.columns]
    numeric_cols = [c for c in candidate_cols if rated[c].notna().sum() >= 5 and rated[c].nunique(dropna=True) > 1]
    if len(numeric_cols) < 2:
        return pd.DataFrame()
    return rated[numeric_cols].corr(method="pearson").round(3)


def assign_rule_based_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Assign transparent, rule-based business segments using available columns."""
    if df.empty:
        return df.copy()
    out = df.copy()

    votes_p75 = float(out["votes"].quantile(0.75)) if "votes" in out.columns and len(out) > 0 else 100.0
    votes_p25 = float(out["votes"].quantile(0.25)) if "votes" in out.columns and len(out) > 0 else 10.0

    def _segment(row: pd.Series) -> str:
        is_rated = bool(row.get("is_rated", True))
        rating = row.get("aggregate_rating", np.nan)
        votes = row.get("votes", 0)
        price = row.get("price_range", np.nan)

        if not is_rated or (pd.notna(votes) and votes <= max(5, votes_p25 * 0.5)):
            return "Low Engagement / Unrated"
        if pd.notna(rating) and rating >= 4.2 and pd.notna(votes) and votes >= votes_p75:
            return "Market Leaders (High Rating & Votes)"
        if pd.notna(price) and price >= 3 and pd.notna(rating) and rating >= 3.8:
            return "Premium Performers"
        if pd.notna(price) and price <= 2 and pd.notna(rating) and rating >= 4.0:
            return "Budget Favorites"
        if pd.notna(rating) and rating < 3.2:
            return "At-Risk / Needs Improvement"
        return "Steady Mid-Market"

    out["business_segment"] = out.apply(_segment, axis=1)
    return out


def perform_kmeans_segmentation(
    df: pd.DataFrame,
    n_clusters: int = 4,
) -> tuple[pd.DataFrame, pd.DataFrame, list[str], str]:
    """
    Run Scikit-learn K-Means clustering on available standardized numerical features.
    Returns (clustered_df, cluster_summary, features_used, methodology_note).
    """
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    rated = get_rated_subset(df)
    if len(rated) < max(12, n_clusters * 3):
        return pd.DataFrame(), pd.DataFrame(), [], (
            "Insufficient rated observations to perform reliable K-Means clustering "
            f"(need at least {max(12, n_clusters * 3)} rated rows; found {len(rated)})."
        )

    work = rated.copy()
    feature_cols: list[str] = ["aggregate_rating"]

    if "votes" in work.columns and work["votes"].notna().sum() == len(work):
        work["log_votes"] = np.log1p(work["votes"].clip(lower=0))
        feature_cols.append("log_votes")

    if "price_range" in work.columns and work["price_range"].notna().sum() >= len(work) * 0.7:
        work["price_range_filled"] = work["price_range"].fillna(work["price_range"].median())
        feature_cols.append("price_range_filled")
    elif "avg_cost_for_two" in work.columns and work["avg_cost_for_two"].notna().sum() >= len(work) * 0.7:
        work["log_cost"] = np.log1p(work["avg_cost_for_two"].fillna(work["avg_cost_for_two"].median()).clip(lower=0))
        feature_cols.append("log_cost")

    if len(feature_cols) < 2:
        return pd.DataFrame(), pd.DataFrame(), feature_cols, (
            "At least 2 numerical features (e.g., rating, votes, price range) are required for clustering."
        )

    X = work[feature_cols].astype(float)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    work["cluster_id"] = kmeans.fit_predict(X_scaled)

    # Summarize clusters dynamically
    agg_dict: dict[str, Any] = {
        "restaurant_name": "count",
        "aggregate_rating": "mean",
    }
    if "votes" in work.columns:
        agg_dict["votes"] = "mean"
    if "price_range" in work.columns:
        agg_dict["price_range"] = "mean"
    if "avg_cost_for_two" in work.columns:
        agg_dict["avg_cost_for_two"] = "median"

    summary = work.groupby("cluster_id").agg(agg_dict).rename(columns={"restaurant_name": "count"}).reset_index()

    # Label clusters relative to overall medians
    med_rating = work["aggregate_rating"].median()
    med_votes = work["votes"].median() if "votes" in work.columns else 0

    labels: dict[int, str] = {}
    for _, row in summary.iterrows():
        cid = int(row["cluster_id"])
        r_hi = row["aggregate_rating"] >= med_rating
        v_hi = row.get("votes", 0) >= med_votes
        p_val = row.get("price_range", 2.0)
        if r_hi and v_hi and p_val >= 2.5:
            lbl = f"Cluster {cid}: Upscale Crowd Favorites"
        elif r_hi and v_hi:
            lbl = f"Cluster {cid}: High-Rated Popular Spots"
        elif r_hi and not v_hi:
            lbl = f"Cluster {cid}: Hidden Gems (High Rating, Lower Votes)"
        elif not r_hi and p_val >= 2.5:
            lbl = f"Cluster {cid}: Premium / Moderate Rating"
        else:
            lbl = f"Cluster {cid}: Value / Developing Segment"
        labels[cid] = lbl

    work["cluster_label"] = work["cluster_id"].map(labels)
    summary["cluster_label"] = summary["cluster_id"].map(labels)
    summary = summary.sort_values("aggregate_rating", ascending=False).reset_index(drop=True)
    for col in ("aggregate_rating", "votes", "price_range", "avg_cost_for_two"):
        if col in summary.columns:
            summary[col] = summary[col].round(2)

    explanation = (
        f"Unsupervised K-Means (k={n_clusters}) fitted on {len(work):,} rated restaurants using "
        f"standardized features: {', '.join(feature_cols)}. Note: This is exploratory segmentation "
        "(not a predictive supervised model); unrated records and missing-cost entries are excluded or median-imputed."
    )
    return work, summary, feature_cols, explanation
