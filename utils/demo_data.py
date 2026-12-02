"""
Demonstration Dataset Generator for DineSense AI.

Generates a clearly-labeled demonstration restaurant dataset matching standard
restaurant directory schemas (e.g., Zomato-style columns) when no user CSV
dataset is present. Includes realistic distributions as well as intentional
minor data-quality issues (duplicates, missing values, unrated 0.0 entries,
and invalid 0,0 coordinates) so the Data Quality Center can demonstrate real
cleaning workflows.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


DEMO_FILENAME = "demo_restaurants.csv"

CITY_CATALOG = [
    # (Country Code, City, Currency, BaseLat, BaseLon, CostScale, Localities)
    (1, "New Delhi", "Indian Rupees(Rs.)", 28.6139, 77.2090, 1.0, ["Connaught Place", "Hauz Khas", "Saket", "Rajouri Garden", "Khan Market", "Karol Bagh"]),
    (1, "Mumbai", "Indian Rupees(Rs.)", 19.0760, 72.8777, 1.25, ["Bandra West", "Andheri West", "Lower Parel", "Colaba", "Powai", "Juhu"]),
    (1, "Bengaluru", "Indian Rupees(Rs.)", 12.9716, 77.5946, 1.15, ["Indiranagar", "Koramangala", "Whitefield", "MG Road", "Jayanagar", "HSR Layout"]),
    (1, "Hyderabad", "Indian Rupees(Rs.)", 17.3850, 78.4867, 0.95, ["Banjara Hills", "Jubilee Hills", "Gachibowli", "Madhapur", "Secunderabad"]),
    (1, "Pune", "Indian Rupees(Rs.)", 18.5204, 73.8567, 0.95, ["Koregaon Park", "Viman Nagar", "Baner", "Kothrud", "Shivaji Nagar"]),
    (1, "Chennai", "Indian Rupees(Rs.)", 13.0827, 80.2707, 0.90, ["T. Nagar", "Adyar", "Velachery", "Anna Nagar", "Nungambakkam"]),
    (1, "Kolkata", "Indian Rupees(Rs.)", 22.5726, 88.3639, 0.85, ["Park Street", "Salt Lake", "Ballygunge", "New Town", "Camac Street"]),
    (214, "Dubai", "Emirati Diram(AED)", 25.2048, 55.2708, 0.14, ["Downtown Dubai", "Dubai Marina", "Jumeirah", "Deira", "Business Bay"]),
    (215, "London", "Pounds(£)", 51.5072, -0.1276, 0.055, ["Soho", "Covent Garden", "Shoreditch", "Camden", "Kensington"]),
    (216, "New York", "Dollar($)", 40.7128, -74.0060, 0.065, ["Manhattan", "Brooklyn", "SoHo", "Midtown", "East Village"]),
    (184, "Singapore", "Dollar($)", 1.3521, 103.8198, 0.075, ["Orchard", "Marina Bay", "Clarke Quay", "Chinatown", "Bugis"]),
]

CUISINE_POOLS = [
    "North Indian", "Chinese", "Fast Food", "Italian", "Cafe",
    "South Indian", "Desserts", "Continental", "Bakery", "Biryani",
    "Mughlai", "Street Food", "Japanese", "Mexican", "Seafood",
    "Thai", "Mediterranean", "American", "Healthy Food", "Pizza",
]

NAME_PREFIXES = [
    "The", "Royal", "Spice", "Urban", "Bistro", "Golden", "Saffron", "Blue",
    "Grand", "Artisan", "Velvet", "Copper", "Green", "Coastal", "Imperial",
    "Little", "Metro", "Heritage", "Chef's", "Fusion",
]

NAME_CORES = [
    "Kitchen", "Table", "Lounge", "Garden", "Grill", "House", "Pavilion",
    "Cafe", "Tandoor", "Palace", "Junction", "Plate", "Bowl", "Courtyard",
    "Terrace", "Corner", "Atelier", "Hub", "Bazaar", "Cantina",
]


def _rating_meta(rating: float) -> tuple[str, str]:
    if rating == 0.0:
        return "White", "Not rated"
    if rating >= 4.5:
        return "Dark Green", "Excellent"
    if rating >= 4.0:
        return "Green", "Very Good"
    if rating >= 3.5:
        return "Yellow", "Good"
    if rating >= 2.5:
        return "Orange", "Average"
    return "Red", "Poor"


def generate_demo_dataset(output_path: str | Path, n_rows: int = 520, seed: int = 42) -> pd.DataFrame:
    """Create a realistic demonstration CSV dataset with minor quality anomalies."""
    rng = np.random.default_rng(seed)
    rows: list[dict] = []

    city_weights = np.array([0.22, 0.16, 0.15, 0.10, 0.08, 0.07, 0.06, 0.05, 0.04, 0.04, 0.03])
    city_weights = city_weights / city_weights.sum()

    cuisine_weights = np.linspace(2.8, 0.5, len(CUISINE_POOLS))
    cuisine_weights = cuisine_weights / cuisine_weights.sum()

    for idx in range(1, n_rows + 1):
        city_info = CITY_CATALOG[int(rng.choice(len(CITY_CATALOG), p=city_weights))]
        country_code, city, currency, base_lat, base_lon, cost_scale, localities = city_info
        locality = str(rng.choice(localities))

        # Slight jitter around city center
        lat = round(base_lat + float(rng.normal(0, 0.035)), 6)
        lon = round(base_lon + float(rng.normal(0, 0.035)), 6)

        # 1 to 3 cuisines per restaurant
        k_cuisines = int(rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20]))
        chosen_cuisines = list(rng.choice(CUISINE_POOLS, size=k_cuisines, replace=False, p=cuisine_weights))
        cuisines_str = ", ".join(chosen_cuisines)

        price_range = int(rng.choice([1, 2, 3, 4], p=[0.36, 0.35, 0.20, 0.09]))
        base_inr_cost = {1: 400, 2: 850, 3: 1650, 4: 3200}[price_range]
        avg_cost = int(max(5, round(base_inr_cost * cost_scale * rng.uniform(0.75, 1.35) / 5) * 5))

        # Service availability correlated realistically with price tier
        has_table = "Yes" if rng.random() < (0.04 + 0.22 * (price_range - 1)) else "No"
        has_delivery = "Yes" if rng.random() < (0.62 if price_range <= 2 else 0.35) else "No"

        # 10% unrated, remainder skewed toward 3.2 - 4.7
        if rng.random() < 0.10:
            rating = 0.0
            votes = int(rng.integers(0, 4))
        else:
            raw_r = float(rng.normal(3.65 + 0.14 * (price_range - 1), 0.45))
            rating = round(float(np.clip(raw_r, 1.9, 4.9)), 1)
            base_votes = int(np.exp(rng.normal(4.3 + 0.65 * (rating - 3.0), 0.95)))
            votes = int(np.clip(base_votes, 4, 9500))

        color, text = _rating_meta(rating)
        name = f"{rng.choice(NAME_PREFIXES)} {rng.choice(NAME_CORES)} {idx}"
        address = f"Plot {int(rng.integers(10, 450))}, {locality}, {city}"

        rows.append({
            "Restaurant ID": 1800000 + idx,
            "Restaurant Name": name,
            "Country Code": country_code,
            "City": city,
            "Address": address,
            "Locality": locality,
            "Longitude": lon,
            "Latitude": lat,
            "Cuisines": cuisines_str,
            "Average Cost for two": avg_cost,
            "Currency": currency,
            "Has Table booking": has_table,
            "Has Online delivery": has_delivery,
            "Price range": price_range,
            "Aggregate rating": rating,
            "Rating color": color,
            "Rating text": text,
            "Votes": votes,
        })

    df = pd.DataFrame(rows)

    # Inject minor realistic data-quality anomalies for Data Quality Center demonstration
    df.loc[5, "Cuisines"] = np.nan
    df.loc[19, "Cuisines"] = np.nan
    df.loc[42, "City"] = " new delhi "
    df.loc[77, "Longitude"] = 0.0
    df.loc[77, "Latitude"] = 0.0
    df.loc[120, "Longitude"] = 0.0
    df.loc[120, "Latitude"] = 0.0
    df.loc[205, "Average Cost for two"] = 0

    # Add 3 duplicate rows
    duplicates = df.iloc[[10, 25, 60]].copy()
    df = pd.concat([df, duplicates], ignore_index=True)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df
