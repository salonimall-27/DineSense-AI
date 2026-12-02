"""
SQLite Database Layer for DineSense AI.

Manages persistence of cleaned restaurant records, normalized cuisine mappings,
and analysis history in database/restaurants.db, and executes analytical SQL queries.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
import pandas as pd

from utils.analytics import explode_cuisines


PREBUILT_SQL_QUERIES: dict[str, dict[str, str]] = {
    "Top Cities by Restaurant Count & Avg Rating": {
        "description": "Ranks cities by restaurant volume alongside rated count, average rating, and total votes.",
        "sql": """SELECT
    city,
    COUNT(*) AS total_restaurants,
    SUM(CASE WHEN is_rated = 1 THEN 1 ELSE 0 END) AS rated_restaurants,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    SUM(votes) AS total_votes,
    ROUND(AVG(CASE WHEN avg_cost_for_two > 0 THEN avg_cost_for_two END), 1) AS avg_cost_for_two
FROM restaurants
GROUP BY city
ORDER BY total_restaurants DESC, avg_rating DESC
LIMIT 15;""",
    },
    "Top Cuisines Performance Analysis": {
        "description": "Evaluates normalized cuisines by outlet presence, average rating, and vote engagement.",
        "sql": """SELECT
    rc.cuisine,
    COUNT(*) AS outlet_count,
    ROUND(AVG(CASE WHEN r.is_rated = 1 THEN r.aggregate_rating END), 2) AS avg_rating,
    SUM(r.votes) AS total_votes,
    ROUND(AVG(CASE WHEN r.avg_cost_for_two > 0 THEN r.avg_cost_for_two END), 1) AS avg_cost_for_two
FROM restaurant_cuisines rc
JOIN restaurants r ON rc.row_idx = r.row_idx
GROUP BY rc.cuisine
HAVING COUNT(*) >= 3
ORDER BY outlet_count DESC, avg_rating DESC
LIMIT 20;""",
    },
    "Price Tier Performance & Service Adoption": {
        "description": "Compares restaurant counts, average rating, cost, and service rates across price ranges (1-4).",
        "sql": """SELECT
    CAST(price_range AS INTEGER) AS price_tier,
    COUNT(*) AS restaurant_count,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(avg_cost_for_two), 1) AS avg_cost_for_two,
    ROUND(100.0 * SUM(CASE WHEN has_online_delivery = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS online_delivery_pct,
    ROUND(100.0 * SUM(CASE WHEN has_table_booking = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS table_booking_pct
FROM restaurants
WHERE price_range IS NOT NULL
GROUP BY CAST(price_range AS INTEGER)
ORDER BY price_tier ASC;""",
    },
    "Online Delivery Comparison": {
        "description": "Compares rated volume, mean rating, and customer votes by online delivery status.",
        "sql": """SELECT
    has_online_delivery AS online_delivery,
    COUNT(*) AS restaurant_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM restaurants), 1) AS share_pct,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(votes), 1) AS avg_votes
FROM restaurants
GROUP BY has_online_delivery
ORDER BY restaurant_count DESC;""",
    },
    "Table Booking Analysis": {
        "description": "Analyzes dining tiers and ratings segmented by table booking availability.",
        "sql": """SELECT
    has_table_booking AS table_booking,
    COUNT(*) AS restaurant_count,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(price_range), 2) AS avg_price_tier,
    ROUND(AVG(votes), 1) AS avg_votes
FROM restaurants
GROUP BY has_table_booking
ORDER BY restaurant_count DESC;""",
    },
    "Top Rated Restaurants (Min 50 Votes)": {
        "description": "Lists highest-rated establishments with meaningful customer vote volume.",
        "sql": """SELECT
    restaurant_name,
    city,
    cuisines,
    price_range,
    aggregate_rating,
    votes,
    has_online_delivery,
    has_table_booking
FROM restaurants
WHERE is_rated = 1 AND votes >= 50
ORDER BY aggregate_rating DESC, votes DESC
LIMIT 20;""",
    },
    "City Rating & Delivery Matrix": {
        "description": "Compares delivery adoption and rating excellence across major cities.",
        "sql": """SELECT
    city,
    COUNT(*) AS outlets,
    ROUND(100.0 * SUM(CASE WHEN has_online_delivery = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS delivery_pct,
    ROUND(100.0 * SUM(CASE WHEN has_table_booking = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS booking_pct,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating
FROM restaurants
GROUP BY city
HAVING COUNT(*) >= 5
ORDER BY avg_rating DESC, outlets DESC;""",
    },
}


def sync_dataframe_to_sqlite(
    df: pd.DataFrame,
    db_path: str | Path,
    source_name: str,
    quality_score: float,
    is_demo_data: bool,
) -> None:
    """Persist cleaned dataset, normalized cuisines, and an analysis history entry into SQLite."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    work = df.copy()
    work.insert(0, "row_idx", range(1, len(work) + 1))

    # Ensure standard columns exist in SQLite schema even for minimal datasets
    expected_defaults = {
        "restaurant_name": "Unknown",
        "city": "Unknown",
        "country": "Unknown",
        "cuisines": "Not Specified",
        "price_range": None,
        "avg_cost_for_two": None,
        "aggregate_rating": None,
        "votes": 0,
        "has_online_delivery": "Unknown",
        "has_table_booking": "Unknown",
        "is_rated": 0,
        "has_valid_coords": 0,
    }
    for col, default in expected_defaults.items():
        if col not in work.columns:
            work[col] = default

    for bool_col in ("is_rated", "has_valid_coords"):
        if bool_col in work.columns:
            work[bool_col] = work[bool_col].astype(int)

    exploded = explode_cuisines(work)
    if not exploded.empty:
        cuisine_tbl = exploded[["row_idx", "cuisine_item"]].rename(columns={"cuisine_item": "cuisine"})
    else:
        cuisine_tbl = pd.DataFrame(columns=["row_idx", "cuisine"])

    rated = work[work["is_rated"] == 1]
    avg_rating = round(float(rated["aggregate_rating"].mean()), 2) if not rated.empty else None

    with sqlite3.connect(db_file) as conn:
        work.to_sql("restaurants", conn, if_exists="replace", index=False)
        cuisine_tbl.to_sql("restaurant_cuisines", conn, if_exists="replace", index=False)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analyzed_at TEXT NOT NULL,
                source_name TEXT NOT NULL,
                is_demo_data INTEGER NOT NULL,
                row_count INTEGER NOT NULL,
                city_count INTEGER NOT NULL,
                avg_rating REAL,
                quality_score REAL NOT NULL
            )
        """)
        conn.execute(
            """
            INSERT INTO analysis_history (
                analyzed_at, source_name, is_demo_data, row_count, city_count, avg_rating, quality_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                source_name,
                1 if is_demo_data else 0,
                int(len(work)),
                int(work["city"].nunique()) if "city" in work.columns else 0,
                avg_rating,
                float(quality_score),
            ),
        )
        conn.commit()


def execute_read_query(db_path: str | Path, sql_query: str) -> pd.DataFrame:
    """Safely execute a read-only SELECT / WITH SQL query against SQLite."""
    cleaned = sql_query.strip()
    if not cleaned:
        raise ValueError("SQL query is empty.")

    # Strip leading SQL comments before validating statement type
    no_comments = re.sub(r"(--[^\n]*\n|/\*.*?\*/)", " ", cleaned, flags=re.S).strip()
    upper = no_comments.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only read-only SELECT or WITH queries are permitted in the SQL Explorer.")

    forbidden = r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|ATTACH|DETACH|VACUUM|PRAGMA)\b"
    if re.search(forbidden, upper):
        raise ValueError("Write or schema-modifying SQL statements are blocked for safety.")

    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(cleaned, conn)


def get_analysis_history(db_path: str | Path, limit: int = 10) -> pd.DataFrame:
    """Fetch recent dataset analysis runs logged in SQLite."""
    db_file = Path(db_path)
    if not db_file.exists():
        return pd.DataFrame()
    with sqlite3.connect(db_file) as conn:
        try:
            return pd.read_sql_query(
                f"SELECT id, analyzed_at, source_name, is_demo_data, row_count, city_count, avg_rating, quality_score "
                f"FROM analysis_history ORDER BY id DESC LIMIT {int(limit)}",
                conn,
            )
        except Exception:
            return pd.DataFrame()
