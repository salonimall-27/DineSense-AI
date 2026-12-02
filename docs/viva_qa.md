# DineSense AI — Viva Questions & Answers Guide

## 1. Project Overview & Motivation
**Q1. What problem does DineSense AI solve?**  
**A:** Restaurant directory datasets are typically noisy—containing unrated `0.0` records mixed with low ratings, `(0, 0)` coordinates, inconsistent city casing, multi-value comma-separated cuisines, and duplicate records. DineSense AI provides an end-to-end SaaS Business Intelligence platform that cleans, validates, stores in SQLite, visualizes, and extracts actionable insights and executive reports without inventing any numbers.

**Q2. Why did you choose Streamlit + SQLite + Plotly instead of a heavy JS stack?**  
**A:** Our goal was rapid analytical iteration and seamless reproducibility in Python. Streamlit enables reactive multipage UIs in pure Python, Plotly provides interactive hover/zoom charts, Folium/PyDeck handle geospatial rendering, and SQLite gives a zero-configuration relational database for SQL queries and run history.

## 2. Data Cleaning & Quality Engineering
**Q3. How do you handle `Aggregate Rating = 0.0` in restaurant datasets?**  
**A:** In Zomato-style datasets, `0.0` (`Not rated`) means no sufficient ratings exist yet—not that the food was terrible. Mixing `0.0` into mean ratings artificially drags down city and cuisine averages. In `utils/data_cleaning.py`, we create an explicit `is_rated` boolean flag and compute average ratings strictly on `is_rated == True` while reporting the unrated count transparently.

**Q4. How do you handle invalid geographic coordinates?**  
**A:** Records with missing coordinates, `(0.0, 0.0)` null-island points, or out-of-range lat/lon values (`|lat| > 90` or `|lon| > 180`) are flagged with `has_valid_coords = False`. They are excluded from Folium/PyDeck map plots while still preserved for non-geographic KPIs.

**Q5. How do you calculate the Data Quality Score?**  
**A:** It is a weighted composite (0–100) of **Completeness (45%)** across core fields, **Uniqueness (30%)** based on duplicate rate, and **Validity (25%)** based on valid coordinates and rated-record share.

**Q6. What happens if a user uploads a CSV with different column names or missing columns?**  
**A:** `utils/data_loader.py` runs case-insensitive alias matching (e.g., `approx_cost(for two people)` -> `avg_cost_for_two`, `rate` -> `aggregate_rating`). If recommended columns are missing, it logs non-fatal warnings and degrades gracefully without crashing.

## 3. Analytics, SQL & Machine Learning
**Q7. Why do you explode the `Cuisines` column?**  
**A:** Many restaurants list multiple cuisines (e.g., `"North Indian, Chinese, Fast Food"`). Counting the raw string treats combinations as separate categories. `explode_cuisines()` splits comma-separated values so each cuisine's true outlet presence and average rating are measured accurately—both in Pandas and in the normalized SQLite `restaurant_cuisines` table.

**Q8. Why do you apply `np.log1p` to `votes` before K-Means clustering?**  
**A:** Customer votes are heavily right-skewed (a few viral restaurants have thousands of votes while most have tens or hundreds). Applying `log1p(votes)` compresses extreme skew before `StandardScaler` normalization so distance-based K-Means clusters remain balanced.

**Q9. Is your K-Means model supervised or predictive?**  
**A:** No, K-Means is **unsupervised** clustering used purely for exploratory market segmentation (e.g., Upscale Crowd Favorites vs. Hidden Gems). We also explicitly avoid time-series forecasting because the dataset is a cross-sectional snapshot without timestamps.

**Q10. How do you secure the interactive SQL Analytics tab?**  
**A:** `execute_read_query()` strips comments, enforces that queries start with `SELECT` or `WITH`, and blocks mutating keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `ATTACH`, `PRAGMA`) via regex validation before opening SQLite.

## 4. Chatbot, Reporting & Architecture
**Q11. How does the "Ask Your Data" chatbot guarantee zero hallucinated numbers?**  
**A:** Instead of calling an ungrounded LLM that might invent numbers, `answer_data_question()` parses intent, city, and cuisine entities from the user's question and executes deterministic Pandas aggregations directly against the active filtered DataFrame, returning both the exact calculated answer and the supporting table.

**Q12. How do PDF and Excel exports work?**  
**A:** `utils/report_utils.py` generates multi-sheet `.xlsx` files via OpenPyXL and compiles `.pdf` executive reports via ReportLab, embedding live KPI tables, top cities/cuisines, high-DPI Matplotlib charts, smart insights, and limitations.
