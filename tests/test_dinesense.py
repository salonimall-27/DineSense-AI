"""Automated unit and integration tests for DineSense AI."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import pytest

from utils.analytics import (
    assign_rule_based_segments,
    compute_correlations,
    compute_kpis,
    get_city_summary,
    get_cuisine_summary,
    get_price_analysis,
    get_rating_tier_breakdown,
    perform_kmeans_segmentation,
)
from utils.data_cleaning import clean_restaurant_data
from utils.data_loader import inspect_and_wrap_dataset, map_columns
from utils.database import PREBUILT_SQL_QUERIES, execute_read_query, sync_dataframe_to_sqlite
from utils.demo_data import generate_demo_dataset
from utils.insights_engine import answer_data_question, generate_smart_insights
from utils.report_utils import export_csv_bytes, export_excel_bytes, generate_pdf_report_bytes


@pytest.fixture()
def demo_raw_df(tmp_path: Path) -> pd.DataFrame:
    return generate_demo_dataset(tmp_path / "demo.csv", n_rows=120, seed=7)


def test_column_alias_mapping():
    raw = pd.DataFrame({
        "name": ["Spice Hub", "Cafe Blue"],
        "listed_in(city)": ["Pune", "Mumbai"],
        "cuisine": ["North Indian, Chinese", "Cafe"],
        "approx_cost(for two people)": ["800", "450"],
        "rate": ["4.2/5", "3.8/5"],
        "votes": ["120", "45"],
        "online_order": ["Yes", "No"],
    })
    mapped, mapping = map_columns(raw)
    assert "restaurant_name" in mapped.columns
    assert "city" in mapped.columns
    assert "cuisines" in mapped.columns
    assert "avg_cost_for_two" in mapped.columns
    assert "aggregate_rating" in mapped.columns
    assert "has_online_delivery" in mapped.columns
    assert len(mapping) >= 6


def test_data_cleaning_and_quality_score(demo_raw_df: pd.DataFrame):
    wrapped = inspect_and_wrap_dataset(demo_raw_df, "demo.csv", is_demo_data=True)
    cleaned, report = clean_restaurant_data(wrapped.mapped_df)

    # Demo generator appends 3 duplicate rows
    assert report.duplicates_removed >= 1
    assert report.final_rows < report.initial_rows
    assert report.unrated_restaurants > 0
    assert report.rated_restaurants > 0
    assert report.invalid_coordinates_flagged >= 1
    assert 0.0 <= report.quality_score <= 100.0
    assert (cleaned["has_valid_coords"] == False).sum() == report.invalid_coordinates_flagged  # noqa: E712


def test_kpis_and_analytics(demo_raw_df: pd.DataFrame):
    wrapped = inspect_and_wrap_dataset(demo_raw_df, "demo.csv", is_demo_data=True)
    cleaned, _ = clean_restaurant_data(wrapped.mapped_df)

    kpis = compute_kpis(cleaned)
    assert kpis["total_restaurants"] == len(cleaned)
    assert kpis["rated_count"] + kpis["unrated_count"] == len(cleaned)
    assert 1.0 <= kpis["avg_rating"] <= 5.0
    assert kpis["total_cities"] > 0
    assert kpis["total_cuisines"] > 0

    city_df = get_city_summary(cleaned)
    assert not city_df.empty
    assert city_df["restaurant_count"].sum() == len(cleaned)

    cuisine_df = get_cuisine_summary(cleaned, top_n=10)
    assert not cuisine_df.empty
    assert len(cuisine_df) <= 10

    tier_df = get_rating_tier_breakdown(cleaned)
    assert tier_df["count"].sum() == len(cleaned)

    price_df = get_price_analysis(cleaned)
    assert not price_df.empty

    corr_df = compute_correlations(cleaned)
    assert not corr_df.empty

    seg_df = assign_rule_based_segments(cleaned)
    assert "business_segment" in seg_df.columns

    clustered, c_sum, feats, msg = perform_kmeans_segmentation(cleaned, n_clusters=3)
    assert not clustered.empty
    assert len(c_sum) == 3
    assert len(feats) >= 2
    assert "K-Means" in msg


def test_sqlite_sync_and_readonly_guard(demo_raw_df: pd.DataFrame, tmp_path: Path):
    wrapped = inspect_and_wrap_dataset(demo_raw_df, "demo.csv", is_demo_data=True)
    cleaned, report = clean_restaurant_data(wrapped.mapped_df)
    db_file = tmp_path / "test_restaurants.db"

    sync_dataframe_to_sqlite(cleaned, db_file, "demo.csv", report.quality_score, is_demo_data=True)
    assert db_file.exists()

    for _, qmeta in PREBUILT_SQL_QUERIES.items():
        res = execute_read_query(db_file, qmeta["sql"])
        assert isinstance(res, pd.DataFrame)

    with pytest.raises(ValueError):
        execute_read_query(db_file, "DROP TABLE restaurants;")


def test_insights_chatbot_and_exports(demo_raw_df: pd.DataFrame):
    wrapped = inspect_and_wrap_dataset(demo_raw_df, "demo.csv", is_demo_data=True)
    cleaned, report = clean_restaurant_data(wrapped.mapped_df)

    insights = generate_smart_insights(cleaned, report)
    assert len(insights["positive_insights"]) > 0
    assert "Sample Size" in insights["storytelling_narrative"]

    ans, tbl = answer_data_question(cleaned, "Which city has the highest number of restaurants?")
    assert "highest number of restaurants" in ans.lower()
    assert tbl is not None and not tbl.empty

    ans_budget, tbl_budget = answer_data_question(cleaned, "Show budget restaurants in New Delhi")
    assert "budget" in ans_budget.lower() or "no budget" in ans_budget.lower()

    csv_b = export_csv_bytes(cleaned)
    assert len(csv_b) > 100

    xlsx_b = export_excel_bytes(cleaned, report)
    assert xlsx_b[:2] == b"PK"

    pdf_b = generate_pdf_report_bytes(cleaned, "demo.csv", is_demo_data=True, cleaning_report=report)
    assert pdf_b[:4] == b"%PDF"


def test_graceful_handling_of_minimal_dataset():
    minimal = pd.DataFrame({"Restaurant Name": ["Alpha", "Beta"], "City": ["Delhi", "Pune"]})
    wrapped = inspect_and_wrap_dataset(minimal, "minimal.csv", is_demo_data=False)
    assert "cuisines" in wrapped.missing_recommended
    cleaned, report = clean_restaurant_data(wrapped.mapped_df)
    assert len(cleaned) == 2
    kpis = compute_kpis(cleaned)
    assert kpis["total_restaurants"] == 2
    assert kpis["avg_rating"] is None
