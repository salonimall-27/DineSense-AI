"""
Dataset Loader & Schema Detector for DineSense AI.

Handles CSV and Excel files, automatic encoding detection, flexible column-name
alias mapping, country-code enrichment, and automatic discovery of user-placed
datasets vs. demonstration data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any
import pandas as pd

from utils.demo_data import DEMO_FILENAME, generate_demo_dataset


COUNTRY_CODE_MAP: dict[int, str] = {
    1: "India",
    14: "Australia",
    30: "Brazil",
    37: "Canada",
    94: "Indonesia",
    148: "New Zealand",
    162: "Philippines",
    166: "Qatar",
    184: "Singapore",
    189: "South Africa",
    191: "Sri Lanka",
    208: "Turkey",
    214: "UAE",
    215: "United Kingdom",
    216: "United States",
}

# Canonical column name -> lowercase aliases
COLUMN_ALIASES: dict[str, list[str]] = {
    "restaurant_id": ["restaurant id", "restaurant_id", "res_id", "id", "rest_id"],
    "restaurant_name": ["restaurant name", "restaurant_name", "name", "title", "outlet_name"],
    "country_code": ["country code", "country_code", "country_id"],
    "country": ["country", "country name", "country_name"],
    "city": ["city", "city_name", "town", "listed_in(city)"],
    "address": ["address", "full_address", "street_address"],
    "locality": ["locality", "location", "area", "neighborhood", "neighbourhood", "locality verbose"],
    "longitude": ["longitude", "lon", "lng", "long"],
    "latitude": ["latitude", "lat"],
    "cuisines": ["cuisines", "cuisine", "category", "categories", "food_type"],
    "avg_cost_for_two": [
        "average cost for two", "avg_cost_for_two", "average_cost_for_two",
        "approx_cost(for two people)", "cost_for_two", "cost", "average_cost",
    ],
    "currency": ["currency", "curr"],
    "has_table_booking": ["has table booking", "has_table_booking", "table_booking", "book_table"],
    "has_online_delivery": ["has online delivery", "has_online_delivery", "online_delivery", "online_order"],
    "price_range": ["price range", "price_range", "price_tier", "price_category"],
    "aggregate_rating": ["aggregate rating", "aggregate_rating", "rating", "rate", "avg_rating"],
    "rating_color": ["rating color", "rating_color"],
    "rating_text": ["rating text", "rating_text", "rating_label"],
    "votes": ["votes", "vote_count", "reviews_count", "num_votes"],
}

CORE_RECOMMENDED_COLUMNS = [
    "restaurant_name",
    "city",
    "cuisines",
    "aggregate_rating",
    "votes",
    "price_range",
]


@dataclass
class LoadedDataset:
    raw_df: pd.DataFrame
    mapped_df: pd.DataFrame
    column_mapping: dict[str, str]
    available_canonical: list[str]
    missing_recommended: list[str]
    source_name: str
    is_demo_data: bool
    warnings: list[str] = field(default_factory=list)


def _normalize_col_key(name: str) -> str:
    return " ".join(str(name).strip().lower().replace("_", " ").split())


def map_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Map raw column names to canonical DineSense AI column names without dropping extras."""
    alias_lookup: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            alias_lookup[_normalize_col_key(alias)] = canonical

    mapping: dict[str, str] = {}
    used_canonical: set[str] = set()

    for orig_col in df.columns:
        key = _normalize_col_key(orig_col)
        canonical = alias_lookup.get(key)
        if canonical and canonical not in used_canonical:
            mapping[str(orig_col)] = canonical
            used_canonical.add(canonical)

    mapped_df = df.rename(columns=mapping).copy()

    # Derive country name from country_code if country column is absent
    if "country" not in mapped_df.columns and "country_code" in mapped_df.columns:
        codes = pd.to_numeric(mapped_df["country_code"], errors="coerce")
        mapped_df["country"] = codes.map(COUNTRY_CODE_MAP).fillna(
            codes.apply(lambda x: f"Country {int(x)}" if pd.notna(x) else "Unknown")
        )

    return mapped_df, mapping


def read_dataframe_from_bytes(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Read CSV or Excel bytes into a DataFrame with encoding fallbacks."""
    suffix = Path(filename).suffix.lower()
    buffer = BytesIO(file_bytes)

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(buffer)

    last_err: Exception | None = None
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            buffer.seek(0)
            return pd.read_csv(buffer, encoding=encoding)
        except Exception as exc:  # pragma: no cover - fallback chain
            last_err = exc
    raise ValueError(f"Unable to parse '{filename}' as CSV/Excel: {last_err}")


def read_dataframe_from_path(file_path: str | Path) -> pd.DataFrame:
    """Read a CSV or Excel file from disk."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    return read_dataframe_from_bytes(path.read_bytes(), path.name)


def inspect_and_wrap_dataset(
    raw_df: pd.DataFrame,
    source_name: str,
    is_demo_data: bool = False,
) -> LoadedDataset:
    """Inspect columns, apply canonical mapping, and build warnings."""
    mapped_df, mapping = map_columns(raw_df)
    available = [c for c in COLUMN_ALIASES.keys() if c in mapped_df.columns]
    if "country" in mapped_df.columns and "country" not in available:
        available.append("country")

    missing_rec = [c for c in CORE_RECOMMENDED_COLUMNS if c not in mapped_df.columns]
    warnings: list[str] = []

    if is_demo_data:
        warnings.append(
            "Currently displaying the built-in Demonstration Dataset. "
            "Upload your own CSV/Excel dataset in the sidebar or Data Quality Center to analyze real data."
        )
    if missing_rec:
        warnings.append(
            f"Missing recommended column(s): {', '.join(missing_rec)}. "
            "Related charts and KPIs will gracefully degrade or hide unavailable metrics."
        )
    if len(raw_df) == 0:
        warnings.append("The loaded dataset contains 0 rows.")

    return LoadedDataset(
        raw_df=raw_df,
        mapped_df=mapped_df,
        column_mapping=mapping,
        available_canonical=available,
        missing_recommended=missing_rec,
        source_name=source_name,
        is_demo_data=is_demo_data,
        warnings=warnings,
    )


def find_project_dataset(project_root: str | Path) -> tuple[Path, bool]:
    """
    Locate a real dataset in data/raw/ or project root; otherwise ensure
    the demonstration dataset exists in data/raw/demo_restaurants.csv.
    Returns (path, is_demo_data).
    """
    root = Path(project_root)
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # Prefer any user-supplied CSV/Excel in data/raw/ (excluding demo file)
    for ext in ("*.csv", "*.xlsx", "*.xls"):
        for candidate in sorted(raw_dir.glob(ext)):
            if candidate.name != DEMO_FILENAME:
                return candidate, False

    # Also check project root for any CSV dataset dropped directly there
    for ext in ("*.csv", "*.xlsx", "*.xls"):
        for candidate in sorted(root.glob(ext)):
            return candidate, False

    demo_path = raw_dir / DEMO_FILENAME
    if not demo_path.exists():
        generate_demo_dataset(demo_path)
    return demo_path, True


def load_default_dataset(project_root: str | Path) -> LoadedDataset:
    """Load either the user's real dataset (if present) or the clearly-labeled demo dataset."""
    dataset_path, is_demo = find_project_dataset(project_root)
    raw_df = read_dataframe_from_path(dataset_path)
    return inspect_and_wrap_dataset(raw_df, source_name=dataset_path.name, is_demo_data=is_demo)


def load_uploaded_dataset(file_bytes: bytes, filename: str) -> LoadedDataset:
    """Load and inspect a user-uploaded CSV or Excel file."""
    raw_df = read_dataframe_from_bytes(file_bytes, filename)
    return inspect_and_wrap_dataset(raw_df, source_name=filename, is_demo_data=False)
