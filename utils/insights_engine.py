"""
Smart Insights Engine, Automated Data Storytelling & Ask-Your-Data Chatbot.

Every insight and chatbot response is strictly computed from the active
DataFrame in real time—never hardcoded or invented—and explicitly includes
sample sizes, observation thresholds, and analytical limitations.
"""

from __future__ import annotations

import re
from typing import Any
import numpy as np
import pandas as pd

from utils.analytics import (
    compute_correlations,
    compute_kpis,
    get_city_summary,
    get_cuisine_summary,
    get_price_analysis,
    get_rated_subset,
)
from utils.data_cleaning import CleaningReport


def generate_smart_insights(
    df: pd.DataFrame,
    cleaning_report: CleaningReport | None = None,
) -> dict[str, Any]:
    """Generate categorized business insights and an automated storytelling summary."""
    kpis = compute_kpis(df)
    positive: list[str] = []
    improvements: list[str] = []
    opportunities: list[str] = []
    warnings: list[str] = []

    if df.empty:
        return {
            "positive_insights": [],
            "improvement_areas": [],
            "business_opportunities": [],
            "data_quality_warnings": ["Active filtered dataset has 0 restaurants."],
            "storytelling_narrative": "No observations match the current filter selection.",
        }

    total = kpis["total_restaurants"]
    min_obs = max(3, min(10, int(total * 0.015)))

    city_df = get_city_summary(df)
    eligible_cities = city_df[city_df["rated_count"] >= min_obs].dropna(subset=["avg_rating"]) if not city_df.empty else pd.DataFrame()
    cuisine_df = get_cuisine_summary(df)
    eligible_cuisines = cuisine_df[cuisine_df["rated_count"] >= min_obs].dropna(subset=["avg_rating"]) if not cuisine_df.empty else pd.DataFrame()
    price_df = get_price_analysis(df)

    # Positive insights
    if not city_df.empty:
        top_city = city_df.iloc[0]
        share = round((top_city["restaurant_count"] / total) * 100.0, 1)
        positive.append(
            f"**Leading Market Hub:** **{top_city['city']}** accounts for the largest share with "
            f"**{int(top_city['restaurant_count']):,}** restaurants ({share}% of active dataset)."
        )

    if not eligible_cities.empty:
        best_city = eligible_cities.sort_values(["avg_rating", "rated_count"], ascending=[False, False]).iloc[0]
        positive.append(
            f"**Top-Rated Eligible City:** Among cities with at least {min_obs} rated outlets, "
            f"**{best_city['city']}** achieves the highest average rating of **{best_city['avg_rating']:.2f}/5.0** "
            f"(n={int(best_city['rated_count']):,} rated outlets)."
        )

    if not cuisine_df.empty:
        top_cuisine = cuisine_df.iloc[0]
        positive.append(
            f"**Most Popular Cuisine:** **{top_cuisine['cuisine']}** leads supply with "
            f"**{int(top_cuisine['restaurant_count']):,}** outlets ({top_cuisine['share_pct']}% presence)."
        )

    if not eligible_cuisines.empty:
        best_cuisine = eligible_cuisines.sort_values(["avg_rating", "rated_count"], ascending=[False, False]).iloc[0]
        positive.append(
            f"**Highest-Rated Cuisine (n>={min_obs}):** **{best_cuisine['cuisine']}** averages "
            f"**{best_cuisine['avg_rating']:.2f}/5.0** across {int(best_cuisine['rated_count']):,} rated outlets."
        )

    # Pricing & service insights
    if not price_df.empty:
        dominant_tier = price_df.sort_values("restaurant_count", ascending=False).iloc[0]
        tier_share = round((dominant_tier["restaurant_count"] / total) * 100.0, 1)
        positive.append(
            f"**Dominant Pricing Segment:** **{dominant_tier['price_label']}** represents **{tier_share}%** "
            f"of listings ({int(dominant_tier['restaurant_count']):,} restaurants)."
        )

    if kpis["online_delivery_pct"] is not None:
        deliv_pct = kpis["online_delivery_pct"]
        if deliv_pct < 45.0:
            opportunities.append(
                f"**Digital Delivery Expansion:** Only **{deliv_pct:.1f}%** of restaurants offer online delivery—indicating "
                f"room for aggregator onboarding or ghost-kitchen partnerships across the remaining {100 - deliv_pct:.1f}%."
            )
        else:
            positive.append(
                f"**Strong Delivery Adoption:** **{deliv_pct:.1f}%** of restaurants support online delivery."
            )

    if kpis["table_booking_pct"] is not None and kpis["table_booking_pct"] < 30.0:
        opportunities.append(
            f"**Reservation Enablement Opportunity:** Table booking is offered by only **{kpis['table_booking_pct']:.1f}%** "
            "of establishments; upscale and mid-tier venues could reduce peak-hour churn via digital reservations."
        )

    # Low rating / engagement improvements
    rated_df = get_rated_subset(df)
    if not rated_df.empty:
        low_rated = rated_df[rated_df["aggregate_rating"] < 3.0]
        if len(low_rated) > 0:
            low_pct = round((len(low_rated) / len(rated_df)) * 100.0, 1)
            improvements.append(
                f"**Quality Remediation Segment:** **{len(low_rated):,}** rated restaurants ({low_pct}% of rated outlets) "
                "score below **3.0/5.0**, signaling service or food-consistency gaps."
            )

    if "votes" in df.columns:
        low_eng = df[df["votes"] < 10]
        if len(low_eng) > 0:
            eng_pct = round((len(low_eng) / total) * 100.0, 1)
            improvements.append(
                f"**Low Customer Engagement:** **{len(low_eng):,}** restaurants ({eng_pct}%) have fewer than 10 votes, "
                "limiting customer trust and review visibility."
            )

    # Cuisine supply vs rating gap opportunity
    if not eligible_cuisines.empty and len(eligible_cuisines) >= 5:
        median_count = eligible_cuisines["restaurant_count"].median()
        niche_gems = eligible_cuisines[
            (eligible_cuisines["restaurant_count"] < median_count)
            & (eligible_cuisines["avg_rating"] >= (kpis["avg_rating"] or 3.8))
        ].sort_values("avg_rating", ascending=False)
        if not niche_gems.empty:
            gem = niche_gems.iloc[0]
            opportunities.append(
                f"**High-Satisfaction Niche Cuisine:** **{gem['cuisine']}** maintains a strong "
                f"**{gem['avg_rating']:.2f}/5.0** average rating despite relatively lower supply "
                f"({int(gem['restaurant_count'])} outlets)—a promising differentiation avenue."
            )

    # Correlation observation (strictly non-causal)
    corr_df = compute_correlations(df)
    if not corr_df.empty and "aggregate_rating" in corr_df.columns and "price_range" in corr_df.columns:
        r_val = float(corr_df.loc["aggregate_rating", "price_range"])
        opportunities.append(
            f"**Price-Rating Association:** Pearson correlation between price tier and aggregate rating "
            f"is **r = {r_val:.2f}** (descriptive association only, not causal evidence)."
        )

    # Data quality warnings
    if kpis["unrated_count"] > 0:
        unrated_pct = round((kpis["unrated_count"] / total) * 100.0, 1)
        warnings.append(
            f"**Unrated Records:** **{kpis['unrated_count']:,}** restaurants ({unrated_pct}%) have 0.0 / 'Not rated' "
            "values and are excluded from average rating calculations to avoid downward bias."
        )

    if "has_valid_coords" in df.columns:
        bad_coords = int((~df["has_valid_coords"]).sum())
        if bad_coords > 0:
            warnings.append(
                f"**Coordinate Gaps:** **{bad_coords:,}** record(s) have missing or (0, 0) coordinates and are excluded from map plots."
            )

    if "currency" in df.columns and df["currency"].nunique() > 1:
        warnings.append(
            f"**Multi-Currency Dataset:** Costs span **{df['currency'].nunique()}** distinct currencies; "
            "compare raw `avg_cost_for_two` within a single city/currency or use `price_range` (1-4) across regions."
        )

    if cleaning_report and cleaning_report.duplicates_removed > 0:
        warnings.append(
            f"**Deduplication Applied:** {cleaning_report.duplicates_removed} duplicate record(s) were removed during ingestion."
        )

    # Automated Storytelling Narrative
    story_parts = [
        f"### Executive Data Story (Sample Size: n = {total:,} Restaurants)",
        (
            f"Across **{kpis['total_cities']:,} city market(s)** and **{kpis['total_cuisines']:,} distinct cuisines**, "
            f"rated establishments ({kpis['rated_count']:,} outlets) achieve an overall mean rating of "
            f"**{kpis['avg_rating']:.2f}/5.0** backed by **{kpis['total_votes']:,}** total customer votes."
            if kpis["avg_rating"] is not None
            else f"Across **{kpis['total_cities']:,} city market(s)**, no rated records are available in the active selection."
        ),
    ]

    if not city_df.empty and not cuisine_df.empty:
        story_parts.append(
            f"**Market Concentration & Supply:** **{city_df.iloc[0]['city']}** is the largest cluster "
            f"({int(city_df.iloc[0]['restaurant_count']):,} restaurants), while **{cuisine_df.iloc[0]['cuisine']}** "
            f"is the most widely served cuisine ({int(cuisine_df.iloc[0]['restaurant_count']):,} outlets)."
        )

    if kpis["online_delivery_pct"] is not None or kpis["table_booking_pct"] is not None:
        deliv_str = f"{kpis['online_delivery_pct']:.1f}% online delivery" if kpis["online_delivery_pct"] is not None else "N/A delivery"
        table_str = f"{kpis['table_booking_pct']:.1f}% table booking" if kpis["table_booking_pct"] is not None else "N/A booking"
        story_parts.append(
            f"**Digital & Service Footprint:** Service readiness stands at **{deliv_str}** and **{table_str}**."
        )

    story_parts.append(
        "**Analytical Limitations:** Findings reflect a static cross-sectional snapshot (no time-series columns for demand forecasting), "
        "multi-currency cost differences require within-city or price-tier comparisons, and observed associations (e.g., price vs. rating) "
        "do not imply causation."
    )

    return {
        "positive_insights": positive,
        "improvement_areas": improvements,
        "business_opportunities": opportunities,
        "data_quality_warnings": warnings,
        "storytelling_narrative": "\n\n".join(story_parts),
    }


def _find_city_in_question(df: pd.DataFrame, q_lower: str) -> str | None:
    if "city" not in df.columns:
        return None
    cities = sorted(df["city"].dropna().unique().tolist(), key=lambda s: len(str(s)), reverse=True)
    for c in cities:
        if str(c).lower() in q_lower:
            return str(c)
    return None


def _find_cuisine_in_question(df: pd.DataFrame, q_lower: str) -> str | None:
    cuisine_df = get_cuisine_summary(df)
    if cuisine_df.empty:
        return None
    cuisines = sorted(cuisine_df["cuisine"].tolist(), key=lambda s: len(s), reverse=True)
    for c in cuisines:
        if c.lower() in q_lower:
            return c
    return None


def answer_data_question(df: pd.DataFrame, question: str) -> tuple[str, pd.DataFrame | None]:
    """
    Answer user natural-language analytics questions strictly from actual dataset
    calculations. Returns (markdown_answer, optional_supporting_dataframe).
    """
    if df.empty:
        return "The active filtered dataset has **0 rows**. Please widen your filters or upload a dataset.", None

    q = question.strip()
    q_lower = q.lower()
    kpis = compute_kpis(df)
    matched_city = _find_city_in_question(df, q_lower)
    matched_cuisine = _find_cuisine_in_question(df, q_lower)

    # 1. Budget / affordable / cheap restaurants (optionally in a city)
    if any(w in q_lower for w in ("budget", "cheap", "affordable", "low cost", "inexpensive")):
        sub = df.copy()
        scope_label = "the active dataset"
        if matched_city:
            sub = sub[sub["city"].str.lower() == matched_city.lower()]
            scope_label = f"**{matched_city}**"
        if "price_range" in sub.columns and sub["price_range"].notna().any():
            budget = sub[sub["price_range"] <= 2].copy()
        elif "avg_cost_for_two" in sub.columns and sub["avg_cost_for_two"].notna().any():
            med = sub["avg_cost_for_two"].median()
            budget = sub[sub["avg_cost_for_two"] <= med].copy()
        else:
            return "Neither `price_range` nor `avg_cost_for_two` is available in this dataset to filter budget restaurants.", None

        if budget.empty:
            return f"No budget-tier restaurants were found in {scope_label}.", None

        rated_budget = budget.sort_values(
            by=[c for c in ("aggregate_rating", "votes") if c in budget.columns],
            ascending=False,
        )
        cols = [c for c in ("restaurant_name", "city", "cuisines", "price_range", "avg_cost_for_two", "aggregate_rating", "votes", "has_online_delivery") if c in rated_budget.columns]
        return (
            f"Found **{len(budget):,}** budget-friendly restaurants (Price Tier <= 2) in {scope_label}. "
            f"Showing the top {min(15, len(rated_budget))} by rating & votes:",
            rated_budget[cols].head(15).reset_index(drop=True),
        )

    # 2. City with highest number of restaurants / top cities
    if "city" in q_lower and any(w in q_lower for w in ("highest", "most", "top", "largest", "count", "number")):
        city_df = get_city_summary(df)
        if city_df.empty:
            return "The `city` column is not available in the active dataset.", None
        if "rating" in q_lower or "rated" in q_lower or "best" in q_lower:
            min_obs = max(3, min(10, int(len(df) * 0.015)))
            elig = city_df[city_df["rated_count"] >= min_obs].dropna(subset=["avg_rating"])
            if elig.empty:
                elig = city_df.dropna(subset=["avg_rating"])
            ranked = elig.sort_values(["avg_rating", "rated_count"], ascending=[False, False])
            top = ranked.iloc[0]
            return (
                f"Among cities with at least **{min_obs}** rated restaurants, **{top['city']}** has the highest "
                f"average rating at **{top['avg_rating']:.2f}/5.0** across **{int(top['rated_count']):,}** rated outlets.",
                ranked.head(10).reset_index(drop=True),
            )
        top = city_df.iloc[0]
        return (
            f"**{top['city']}** has the highest number of restaurants with **{int(top['restaurant_count']):,}** outlets "
            f"(average rating **{top['avg_rating']:.2f}/5.0** across rated outlets).",
            city_df.head(10).reset_index(drop=True),
        )

    # 3. Cuisine with highest rating or most popular cuisine
    if "cuisine" in q_lower or "food" in q_lower:
        cuisine_df = get_cuisine_summary(df)
        if cuisine_df.empty:
            return "The `cuisines` column is not available in the active dataset.", None
        if any(w in q_lower for w in ("rating", "rated", "best", "highest average")):
            min_obs = max(3, min(10, int(len(df) * 0.015)))
            elig = cuisine_df[cuisine_df["rated_count"] >= min_obs].dropna(subset=["avg_rating"])
            if elig.empty:
                elig = cuisine_df.dropna(subset=["avg_rating"])
            ranked = elig.sort_values(["avg_rating", "rated_count"], ascending=[False, False])
            top = ranked.iloc[0]
            return (
                f"Among cuisines with at least **{min_obs}** rated outlets, **{top['cuisine']}** has the highest "
                f"average rating at **{top['avg_rating']:.2f}/5.0** ({int(top['rated_count']):,} rated restaurants).",
                ranked.head(10).reset_index(drop=True),
            )
        top = cuisine_df.iloc[0]
        return (
            f"**{top['cuisine']}** is the most popular cuisine, appearing in **{int(top['restaurant_count']):,}** "
            f"restaurants (**{top['share_pct']}%** of the active dataset).",
            cuisine_df.head(10).reset_index(drop=True),
        )

    # 4. City-specific or Cuisine-specific summary query
    if matched_city:
        sub = df[df["city"].str.lower() == matched_city.lower()]
        city_kpis = compute_kpis(sub)
        cols = [c for c in ("restaurant_name", "locality", "cuisines", "price_range", "aggregate_rating", "votes", "has_online_delivery") if c in sub.columns]
        top_tbl = sub.sort_values(by=[c for c in ("aggregate_rating", "votes") if c in sub.columns], ascending=False)[cols].head(10)
        return (
            f"**{matched_city} Snapshot:** **{city_kpis['total_restaurants']:,}** restaurants, "
            f"**{city_kpis['total_cuisines']}** cuisines, average rating **{city_kpis['avg_rating'] or 'N/A'}**, "
            f"online delivery **{city_kpis['online_delivery_pct']}%**, table booking **{city_kpis['table_booking_pct']}%**.",
            top_tbl.reset_index(drop=True),
        )

    if matched_cuisine:
        sub = df[df["cuisines"].fillna("").str.lower().str.contains(re.escape(matched_cuisine.lower()))]
        c_kpis = compute_kpis(sub)
        cols = [c for c in ("restaurant_name", "city", "cuisines", "price_range", "aggregate_rating", "votes") if c in sub.columns]
        top_tbl = sub.sort_values(by=[c for c in ("aggregate_rating", "votes") if c in sub.columns], ascending=False)[cols].head(10)
        return (
            f"**{matched_cuisine} Cuisine Snapshot:** **{c_kpis['total_restaurants']:,}** restaurants across "
            f"**{c_kpis['total_cities']}** cities, average rating **{c_kpis['avg_rating'] or 'N/A'}**, "
            f"total votes **{c_kpis['total_votes']:,}**.",
            top_tbl.reset_index(drop=True),
        )

    # 5. Online delivery / table booking
    if any(w in q_lower for w in ("delivery", "table booking", "booking", "reservation")):
        deliv_yes = int((df["has_online_delivery"] == "Yes").sum()) if "has_online_delivery" in df.columns else 0
        table_yes = int((df["has_table_booking"] == "Yes").sum()) if "has_table_booking" in df.columns else 0
        return (
            f"Out of **{kpis['total_restaurants']:,}** restaurants:\n"
            f"- **Online Delivery:** **{deliv_yes:,}** outlets (**{kpis['online_delivery_pct']}%**)\n"
            f"- **Table Booking:** **{table_yes:,}** outlets (**{kpis['table_booking_pct']}%**)",
            get_price_analysis(df),
        )

    # 6. Price / cost analysis
    if any(w in q_lower for w in ("price", "cost", "expensive", "tier")):
        price_df = get_price_analysis(df)
        if price_df.empty:
            return "Price tier information is unavailable in the active dataset.", None
        dom = price_df.sort_values("restaurant_count", ascending=False).iloc[0]
        return (
            f"The most common tier is **{dom['price_label']}** with **{int(dom['restaurant_count']):,}** restaurants "
            f"(avg rating **{dom['avg_rating']}**). Full price breakdown below:",
            price_df,
        )

    # 7. Unrated / votes / top restaurants / overall KPIs
    if any(w in q_lower for w in ("top restaurant", "best restaurant", "highest rated", "most voted", "votes")):
        rated = get_rated_subset(df)
        sort_col = "votes" if "vote" in q_lower and "votes" in rated.columns else "aggregate_rating"
        cols = [c for c in ("restaurant_name", "city", "cuisines", "price_range", "aggregate_rating", "votes") if c in rated.columns]
        ranked = rated.sort_values(by=[sort_col, "votes"] if sort_col != "votes" else ["votes", "aggregate_rating"], ascending=False)
        return f"Top 10 restaurants ranked by `{sort_col}`:", ranked[cols].head(10).reset_index(drop=True)

    if any(w in q_lower for w in ("unrated", "zero rating", "not rated")):
        return (
            f"There are **{kpis['unrated_count']:,}** unrated restaurants (0.0 / 'Not rated') out of "
            f"**{kpis['total_restaurants']:,}** total records (**{round(kpis['unrated_count']/kpis['total_restaurants']*100, 1)}%**).",
            None,
        )

    # Fallback summary with suggested questions
    return (
        f"Here is the live overview for the active dataset (**{kpis['total_restaurants']:,}** restaurants, "
        f"**{kpis['total_cities']:,}** cities, **{kpis['total_cuisines']:,}** cuisines, avg rating **{kpis['avg_rating'] or 'N/A'}**).\n\n"
        "Try asking specific questions such as:\n"
        "- *Which city has the highest number of restaurants?*\n"
        "- *Which cuisine has the highest average rating?*\n"
        "- *Show budget restaurants in New Delhi*\n"
        "- *How many restaurants offer online delivery and table booking?*\n"
        "- *Show top restaurants by votes*",
        None,
    )
