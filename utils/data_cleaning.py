"""
Data Cleaning & Quality Assessment Engine for DineSense AI.

Cleans restaurant datasets safely without mutating the original DataFrame,
standardizes text and boolean flags, validates coordinates and numeric fields,
distinguishes unrated restaurants (0.0 / 'Not rated') from poor ratings,
detects IQR outliers, and computes an overall Data Quality Score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import numpy as np
import pandas as pd


@dataclass
class CleaningReport:
    initial_rows: int
    final_rows: int
    duplicates_removed: int
    missing_before: dict[str, int]
    missing_after: dict[str, int]
    invalid_coordinates_flagged: int
    unrated_restaurants: int
    rated_restaurants: int
    outliers_detected: dict[str, int]
    actions_taken: list[str]
    quality_score: float
    quality_breakdown: dict[str, float] = field(default_factory=dict)


def _parse_numeric_series(series: pd.Series) -> pd.Series:
    """Extract numeric values from strings like '4.1/5', '1,250', or 'Rs. 500'."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(",", "", regex=False)
        .str.extract(r"(-?\d+(?:\.\d+)?)", expand=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _standardize_yes_no(series: pd.Series) -> pd.Series:
    """Normalize boolean / Yes-No / True-False / 1-0 columns into 'Yes' / 'No' / 'Unknown'."""
    mapping = {
        "yes": "Yes", "y": "Yes", "true": "Yes", "1": "Yes", "available": "Yes",
        "no": "No", "n": "No", "false": "No", "0": "No", "unavailable": "No",
    }
    return (
        series.fillna("Unknown")
        .astype(str)
        .str.strip()
        .str.lower()
        .map(lambda v: mapping.get(v, "Unknown"))
    )


def _iqr_outlier_mask(series: pd.Series) -> pd.Series:
    """Return boolean mask of IQR outliers on positive numeric observations."""
    valid = series.dropna()
    if len(valid) < 8:
        return pd.Series(False, index=series.index)
    q1 = valid.quantile(0.25)
    q3 = valid.quantile(0.75)
    iqr = q3 - q1
    if iqr <= 0:
        return pd.Series(False, index=series.index)
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return series.notna() & ((series < lower) | (series > upper))


def clean_restaurant_data(mapped_df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """
    Clean a canonically-mapped restaurant DataFrame.
    Preserves all rows except true duplicates; flags invalid coordinates and
    unrated restaurants explicitly for transparent downstream analysis.
    """
    df = mapped_df.copy()
    initial_rows = len(df)
    missing_before = {str(col): int(df[col].isna().sum()) for col in df.columns}
    actions: list[str] = []

    if initial_rows == 0:
        empty_report = CleaningReport(
            initial_rows=0,
            final_rows=0,
            duplicates_removed=0,
            missing_before=missing_before,
            missing_after=missing_before,
            invalid_coordinates_flagged=0,
            unrated_restaurants=0,
            rated_restaurants=0,
            outliers_detected={},
            actions_taken=["Dataset is empty; no cleaning performed."],
            quality_score=0.0,
            quality_breakdown={"completeness": 0.0, "uniqueness": 0.0, "validity": 0.0},
        )
        return df, empty_report

    # 1. Standardize text columns
    for text_col in ("restaurant_name", "city", "country", "locality", "address", "cuisines", "currency", "rating_text", "rating_color"):
        if text_col in df.columns:
            df[text_col] = (
                df[text_col]
                .astype("object")
                .where(df[text_col].notna(), np.nan)
            )
            non_null = df[text_col].notna()
            df.loc[non_null, text_col] = (
                df.loc[non_null, text_col]
                .astype(str)
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
            )

    if "city" in df.columns:
        non_null_city = df["city"].notna() & (df["city"].astype(str).str.len() > 0)
        df.loc[non_null_city, "city"] = df.loc[non_null_city, "city"].astype(str).str.title()
        df["city"] = df["city"].fillna("Unknown").replace("", "Unknown")
        actions.append("Trimmed whitespace and standardized casing for City names.")

    if "restaurant_name" in df.columns:
        df["restaurant_name"] = df["restaurant_name"].fillna("Unnamed Restaurant").replace("", "Unnamed Restaurant")

    if "cuisines" in df.columns:
        missing_cuisines = int(df["cuisines"].isna().sum() + (df["cuisines"] == "").sum())
        df["cuisines"] = df["cuisines"].fillna("Not Specified").replace("", "Not Specified")
        if missing_cuisines > 0:
            actions.append(f"Filled {missing_cuisines} missing Cuisine entries with 'Not Specified'.")

    if "locality" in df.columns:
        df["locality"] = df["locality"].fillna("Unknown").replace("", "Unknown")

    if "address" in df.columns:
        df["address"] = df["address"].fillna("Not Provided").replace("", "Not Provided")

    # 2. Remove duplicates (by restaurant_id if available, else full row / name+city+address)
    before_dedup = len(df)
    if "restaurant_id" in df.columns:
        df["restaurant_id_num"] = _parse_numeric_series(df["restaurant_id"])
        df = df.drop_duplicates().copy()
        valid_ids = df["restaurant_id_num"].notna()
        if valid_ids.any():
            dedup_valid = df[valid_ids].drop_duplicates(subset=["restaurant_id_num"], keep="first")
            dedup_invalid = df[~valid_ids]
            df = pd.concat([dedup_valid, dedup_invalid], ignore_index=True)
        df = df.drop(columns=["restaurant_id_num"], errors="ignore")
    else:
        subset_cols = [c for c in ("restaurant_name", "city", "address") if c in df.columns]
        if subset_cols:
            df = df.drop_duplicates(subset=subset_cols, keep="first").copy()
        else:
            df = df.drop_duplicates().copy()

    duplicates_removed = before_dedup - len(df)
    if duplicates_removed > 0:
        actions.append(f"Removed {duplicates_removed} duplicate restaurant record(s).")

    # 3. Validate numeric columns
    if "aggregate_rating" in df.columns:
        df["aggregate_rating"] = _parse_numeric_series(df["aggregate_rating"])
        df["aggregate_rating"] = df["aggregate_rating"].where(
            (df["aggregate_rating"] >= 0) & (df["aggregate_rating"] <= 5),
            np.nan,
        )
        actions.append("Parsed and range-validated Aggregate Rating (0.0 to 5.0).")

    if "votes" in df.columns:
        df["votes"] = _parse_numeric_series(df["votes"]).fillna(0).clip(lower=0).astype(int)

    if "avg_cost_for_two" in df.columns:
        df["avg_cost_for_two"] = _parse_numeric_series(df["avg_cost_for_two"])
        non_pos = int((df["avg_cost_for_two"] <= 0).sum())
        if non_pos > 0:
            df.loc[df["avg_cost_for_two"] <= 0, "avg_cost_for_two"] = np.nan
            actions.append(f"Marked {non_pos} non-positive 'Average Cost for Two' value(s) as missing (NaN).")

    if "price_range" in df.columns:
        df["price_range"] = _parse_numeric_series(df["price_range"])
        df["price_range"] = df["price_range"].where(df["price_range"].isin([1, 2, 3, 4]), np.nan)
    elif "avg_cost_for_two" in df.columns and df["avg_cost_for_two"].notna().sum() >= 4:
        # Derive quartile price tier if missing
        try:
            df["price_range"] = pd.qcut(
                df["avg_cost_for_two"].rank(method="first"),
                q=4,
                labels=[1, 2, 3, 4],
            ).astype(float)
            actions.append("Derived 1-4 Price Range tiers from 'Average Cost for Two' quartiles.")
        except Exception:
            pass

    # 4. Standardize service availability flags
    if "has_online_delivery" in df.columns:
        df["has_online_delivery"] = _standardize_yes_no(df["has_online_delivery"])
    if "has_table_booking" in df.columns:
        df["has_table_booking"] = _standardize_yes_no(df["has_table_booking"])

    # 5. Distinguish unrated vs rated restaurants
    unrated_count = 0
    rated_count = 0
    if "aggregate_rating" in df.columns:
        is_unrated = df["aggregate_rating"].isna() | (df["aggregate_rating"] == 0.0)
        if "rating_text" in df.columns:
            is_unrated = is_unrated | (df["rating_text"].fillna("").str.lower() == "not rated")
        df["is_rated"] = ~is_unrated
        unrated_count = int(is_unrated.sum())
        rated_count = int((~is_unrated).sum())
        actions.append(
            f"Separated {unrated_count} unrated restaurant(s) (0.0 / Not rated) from {rated_count} rated restaurant(s)."
        )

    # 6. Validate geographic coordinates
    invalid_coords = 0
    if "latitude" in df.columns and "longitude" in df.columns:
        df["latitude"] = _parse_numeric_series(df["latitude"])
        df["longitude"] = _parse_numeric_series(df["longitude"])
        valid_mask = (
            df["latitude"].notna()
            & df["longitude"].notna()
            & df["latitude"].between(-90.0, 90.0)
            & df["longitude"].between(-180.0, 180.0)
            & ~((df["latitude"] == 0.0) & (df["longitude"] == 0.0))
        )
        df["has_valid_coords"] = valid_mask
        invalid_coords = int((~valid_mask).sum())
        if invalid_coords > 0:
            actions.append(f"Flagged {invalid_coords} record(s) with missing or invalid (0,0 / out-of-bounds) coordinates.")
    else:
        df["has_valid_coords"] = False

    # 7. Outlier detection (flagged, not deleted, to preserve real high-end / viral restaurants)
    outliers_detected: dict[str, int] = {}
    for num_col in ("avg_cost_for_two", "votes"):
        if num_col in df.columns:
            mask = _iqr_outlier_mask(df[num_col])
            df[f"is_outlier_{num_col}"] = mask
            outliers_detected[num_col] = int(mask.sum())

    if any(v > 0 for v in outliers_detected.values()):
        summary = ", ".join(f"{k}: {v}" for k, v in outliers_detected.items() if v > 0)
        actions.append(f"Flagged IQR statistical outliers ({summary}) without deleting valid records.")

    df = df.reset_index(drop=True)
    missing_after = {str(col): int(df[col].isna().sum()) for col in df.columns if col in mapped_df.columns}

    # 8. Data Quality Score (0-100)
    core_cols = [c for c in ("restaurant_name", "city", "cuisines", "aggregate_rating", "votes", "price_range", "avg_cost_for_two") if c in df.columns]
    if core_cols:
        total_cells = len(df) * len(core_cols)
        non_null_cells = int(df[core_cols].notna().sum().sum())
        completeness = (non_null_cells / total_cells) * 100.0 if total_cells else 0.0
    else:
        completeness = 50.0

    uniqueness = ((initial_rows - duplicates_removed) / initial_rows) * 100.0 if initial_rows else 100.0

    validity_checks: list[float] = []
    if "has_valid_coords" in df.columns and "latitude" in df.columns:
        validity_checks.append(float(df["has_valid_coords"].mean() * 100.0))
    if "is_rated" in df.columns:
        validity_checks.append(float(df["is_rated"].mean() * 100.0))
    validity = float(np.mean(validity_checks)) if validity_checks else 90.0

    quality_score = round(0.45 * completeness + 0.30 * uniqueness + 0.25 * validity, 1)

    report = CleaningReport(
        initial_rows=initial_rows,
        final_rows=len(df),
        duplicates_removed=duplicates_removed,
        missing_before=missing_before,
        missing_after=missing_after,
        invalid_coordinates_flagged=invalid_coords,
        unrated_restaurants=unrated_count,
        rated_restaurants=rated_count,
        outliers_detected=outliers_detected,
        actions_taken=actions,
        quality_score=quality_score,
        quality_breakdown={
            "completeness": round(completeness, 1),
            "uniqueness": round(uniqueness, 1),
            "validity": round(validity, 1),
        },
    )
    return df, report
