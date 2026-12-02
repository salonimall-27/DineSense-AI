-- DineSense AI — Analytical SQL Query Suite (SQLite)
-- Database: database/restaurants.db
-- Tables: restaurants, restaurant_cuisines, analysis_history

-- 1. Top Cities by Restaurant Count & Average Rating
SELECT
    city,
    COUNT(*) AS total_restaurants,
    SUM(CASE WHEN is_rated = 1 THEN 1 ELSE 0 END) AS rated_restaurants,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    SUM(votes) AS total_votes,
    ROUND(AVG(CASE WHEN avg_cost_for_two > 0 THEN avg_cost_for_two END), 1) AS avg_cost_for_two
FROM restaurants
GROUP BY city
ORDER BY total_restaurants DESC, avg_rating DESC
LIMIT 15;

-- 2. Top Cuisines Performance Analysis
SELECT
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
LIMIT 20;

-- 3. Price Tier Performance & Service Adoption
SELECT
    CAST(price_range AS INTEGER) AS price_tier,
    COUNT(*) AS restaurant_count,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(avg_cost_for_two), 1) AS avg_cost_for_two,
    ROUND(100.0 * SUM(CASE WHEN has_online_delivery = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS online_delivery_pct,
    ROUND(100.0 * SUM(CASE WHEN has_table_booking = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS table_booking_pct
FROM restaurants
WHERE price_range IS NOT NULL
GROUP BY CAST(price_range AS INTEGER)
ORDER BY price_tier ASC;

-- 4. Online Delivery Comparison
SELECT
    has_online_delivery AS online_delivery,
    COUNT(*) AS restaurant_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM restaurants), 1) AS share_pct,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(votes), 1) AS avg_votes
FROM restaurants
GROUP BY has_online_delivery
ORDER BY restaurant_count DESC;

-- 5. Table Booking Analysis
SELECT
    has_table_booking AS table_booking,
    COUNT(*) AS restaurant_count,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating,
    ROUND(AVG(price_range), 2) AS avg_price_tier,
    ROUND(AVG(votes), 1) AS avg_votes
FROM restaurants
GROUP BY has_table_booking
ORDER BY restaurant_count DESC;

-- 6. Top Rated Restaurants (Minimum 50 Customer Votes)
SELECT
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
LIMIT 20;

-- 7. City Rating & Service Availability Matrix
SELECT
    city,
    COUNT(*) AS outlets,
    ROUND(100.0 * SUM(CASE WHEN has_online_delivery = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS delivery_pct,
    ROUND(100.0 * SUM(CASE WHEN has_table_booking = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS booking_pct,
    ROUND(AVG(CASE WHEN is_rated = 1 THEN aggregate_rating END), 2) AS avg_rating
FROM restaurants
GROUP BY city
HAVING COUNT(*) >= 5
ORDER BY avg_rating DESC, outlets DESC;
