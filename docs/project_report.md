# DineSense AI — Final-Year B.Tech Major Project Report

## 1. Abstract

DineSense AI is an end-to-end Restaurant Intelligence and Business Analytics Platform built to transform raw restaurant directory data into strategic operational and market decisions. Using an interactive 14-module Streamlit application backed by Pandas, NumPy, SQLite, Plotly, Folium, PyDeck, Scikit-learn, ReportLab, and OpenPyXL, the platform automates schema mapping, data cleaning, quality scoring, SQL querying, K-Means segmentation, rule-based insight generation, and grounded Q&A. Evaluated on demo_restaurants.csv (Demonstration Dataset) (520 cleaned outlets across 11 cities and 20 cuisines), the system achieved a Data Quality Score of 98.4/100 while preserving zero-hallucination analytical integrity.

## 2. Introduction

The food-service and online food-delivery ecosystem generates vast directory datasets capturing outlet locations, cuisine assortments, pricing tiers, service capabilities, and customer ratings. However, raw datasets frequently exhibit structural inconsistencies—such as unrated 0.0 entries, missing values, multi-cuisine comma strings, invalid GPS coordinates, and duplicate rows—that distort naive spreadsheet summaries. DineSense AI bridges the gap between raw data engineering and executive decision-making through a unified SaaS-style Business Intelligence workspace.

## 3. Problem Statement

Decision-makers in hospitality startups, franchise groups, and aggregator platforms face four recurring pain points: (1) manual cleaning of inconsistent CSV schemas; (2) downward rating bias caused by treating unrated 0.0 restaurants as poor performers; (3) inability to map noisy coordinate datasets or compare multi-cuisine offerings accurately; and (4) lack of self-service SQL, natural-language querying, and instant board-ready PDF/Excel exports.

## 4. Objectives

• Automate CSV/Excel ingestion with flexible column alias recognition.
• Separate unrated outlets (0.0 / 'Not rated') from poor ratings and flag invalid (0,0) coordinates.
• Compute dynamic KPIs, city benchmarks, cuisine rankings, and price-service associations.
• Provide interactive Folium/PyDeck maps, SQLite SQL analytics, and Scikit-learn K-Means segmentation.
• Deliver a zero-hallucination Ask-Your-Data chatbot, Competitor Intelligence benchmarker, and PDF/Excel/CSV report exports.

## 5. Scope

The platform covers cross-sectional restaurant directory analytics across 14 interactive pages: Home, Executive Dashboard, Restaurant Explorer, Geographic Intelligence, Cuisine Intelligence, Ratings & Engagement, Pricing & Services, City Comparison, Restaurant Segmentation, Smart Insights & Chatbot, Data Upload & Quality Center, SQL Analytics, Report Generator, and About Project.

## 6. Literature Review

Modern Business Intelligence frameworks emphasize self-service analytics, automated data profiling, and visual storytelling (Few, 2012; Kimball & Ross, 2013). Research on restaurant aggregator platforms shows that rating distributions, vote volumes, and service availability (online delivery and table reservations) exhibit strong skew and multi-collinearity, requiring log-transformations prior to centroid-based clustering (Jain, 2010) and careful separation of unrated cold-start listings.

## 7. Existing System

Traditional workflows rely on static spreadsheets or isolated Jupyter notebooks. Spreadsheets lack reproducible SQL persistence, interactive map clustering, and automated PDF generation, while raw scripts are inaccessible to non-technical hospitality managers during live demonstrations or operational reviews.

## 8. Proposed System

DineSense AI unifies a modular Python analytics backend (`utils/`) with a dark-navy glassmorphism Streamlit frontend (`pages/`), an embedded SQLite relational store (`database/restaurants.db`), and automated ReportLab/OpenPyXL document generators—ensuring every KPI, insight, and chatbot response is dynamically calculated from the active dataset.

## 9. Functional Requirements

• FR1: Upload and parse CSV/Excel files with encoding fallbacks and column alias detection.
• FR2: Clean duplicates, standardize text/boolean flags, validate coordinates, and compute a Data Quality Score.
• FR3: Persist cleaned records, normalized cuisines, and run history in SQLite.
• FR4: Filter dynamically by Country, City, Cuisine, Rating, Price Range, Delivery, and Table Booking.
• FR5: Execute read-only SQL queries, K-Means clustering, grounded Q&A chatbot, and PDF/Excel/CSV exports.

## 10. Non-Functional Requirements

• Reliability: Graceful degradation when optional columns are missing.
• Security: Read-only SQL validation blocking DDL/DML mutations.
• Usability: Responsive glassmorphism SaaS layout with clear empty states and tooltips.
• Transparency: Explicit sample sizes, demo-data badges, and non-causal correlation disclaimers.

## 11. Hardware and Software Requirements

• Hardware: Dual-core/Quad-core CPU (x64), 8 GB RAM minimum, 500 MB free disk space.
• Software: Windows/Linux/macOS, Python 3.10+ (verified on Python 3.14.8), Streamlit, Pandas, NumPy, Plotly, Folium, PyDeck, Scikit-learn, SQLite3, ReportLab, OpenPyXL, python-docx, python-pptx, Pytest.

## 12. System Architecture

DineSense AI follows a 7-layer modular architecture: (1) Data Ingestion & Alias Mapper, (2) Data Cleaning & Quality Scorecard, (3) SQLite Persistence Layer, (4) Core Analytics & K-Means Engine, (5) Smart Insights & Grounded Chatbot, (6) Plotly/Folium/ReportLab Output Layer, and (7) Streamlit 14-Page UI.

## 13. Data Flow Diagram (DFD)

Level-0/Level-1 Data Flow moves sequentially from Raw CSV/Excel Ingestion -> Canonical Mapping & Cleaning -> SQLite Normalization (`restaurants` & `restaurant_cuisines`) -> Dynamic Filtering & Aggregation -> Visual Dashboards, Insights, and Exported PDF/Excel Artifacts.

## 14. Use Case Diagram

Primary Actors: Business Analyst, Restaurant Owner/Manager, and Academic Evaluator. Key Use Cases: Upload Dataset, Audit Data Quality, Explore Executive KPIs, Filter Geographic Clusters, Compare Cities/Competitors, Run SQL Queries, Ask Analytics Chatbot, and Export Executive PDF/Excel Reports.

## 15. Database Design

SQLite (`database/restaurants.db`) stores three tables:
• `restaurants`: Cleaned outlet-level records with `row_idx`, standardized flags (`is_rated`, `has_valid_coords`), ratings, votes, and costs.
• `restaurant_cuisines`: Normalized 1-to-many mapping (`row_idx`, `cuisine`) enabling accurate SQL `GROUP BY` cuisine queries.
• `analysis_history`: Audit log recording `analyzed_at`, `source_name`, `row_count`, `avg_rating`, and `quality_score`.

## 16. Data Cleaning Methodology

Applied to demo_restaurants.csv (Demonstration Dataset): Initial rows = 523; Duplicates removed = 3; Final rows = 520; Rated vs Unrated separated = 465 vs 55; Invalid coordinates flagged = 2; Composite Data Quality Score = 98.4/100.

## 17. Exploratory Data Analysis

Across 520 cleaned restaurants, New Delhi leads city supply with 113 outlets, and Chinese is the most prevalent cuisine (88 outlets). Rated outlets average 3.78/5.0 across 97,392 cumulative votes. Online delivery is offered by 55.6% of outlets while table booking stands at 26.7%.

## 18. SQL Implementation

Seven analytical SQL queries in `sql/restaurant_queries.sql` benchmark top cities, normalized cuisines, price-tier service adoption, delivery vs. non-delivery ratings, table booking tiers, and minimum-vote top restaurants. An interactive read-only SQL editor allows ad-hoc `SELECT`/`WITH` exploration.

## 19. Dashboard Implementation

Implemented across 14 dedicated modules under `pages/` styled via `assets/styles.css`. Features include responsive 8-card KPI headers, Plotly dark-theme visualizations, Folium MarkerCluster & PyDeck 3D Hexagon maps, Card/Table Restaurant Explorer, Competitor Intelligence benchmarker, and live chat UI.

## 20. Results and Discussion

Automated findings generated on the active dataset:
• Leading Market Hub: New Delhi accounts for the largest share with 113 restaurants (21.7% of active dataset).
• Top-Rated Eligible City: Among cities with at least 7 rated outlets, Pune achieves the highest average rating of 3.95/5.0 (n=42 rated outlets).
• Most Popular Cuisine: Chinese leads supply with 88 outlets (16.9% presence).
• Highest-Rated Cuisine (n>=7): Japanese averages 3.91/5.0 across 36 rated outlets.
• Dominant Pricing Segment: Tier 2 (Moderate) represents 38.8% of listings (202 restaurants).
• Strong Delivery Adoption: 55.6% of restaurants support online delivery.
• Reservation Enablement Opportunity: Table booking is offered by only 26.7% of establishments; upscale and mid-tier venues could reduce peak-hour churn via digital reservations.
• High-Satisfaction Niche Cuisine: Japanese maintains a strong 3.91/5.0 average rating despite relatively lower supply (38 outlets)—a promising differentiation avenue.
• Price-Rating Association: Pearson correlation between price tier and aggregate rating is r = 0.29 (descriptive association only, not causal evidence).

## 21. Limitations

• Cross-sectional dataset without date/time columns—time-series revenue or demand forecasting is intentionally omitted.
• Multi-currency raw `Average Cost for Two` values must be compared within a single currency or via normalized `Price Range` (1–4).
• Unsupervised K-Means clustering segments outlets descriptively rather than predicting future ratings.

## 22. Future Scope

• Live integration with restaurant POS and delivery aggregator APIs.
• Transformer-based NLP sentiment extraction from customer text reviews.
• Geospatial catchment-area white-space scoring using demographic overlays.

## 23. Conclusion

DineSense AI successfully delivers a production-grade Restaurant Intelligence & Business Analytics Platform. Verified across 520 records and automated unit/integration tests, it enables analysts and hospitality stakeholders to turn raw directory data into reliable, exportable business decisions.

## 24. References

1. McKinney, W. (2022). Python for Data Analysis (3rd ed.). O'Reilly Media.
2. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR 12.
3. Streamlit Documentation — https://docs.streamlit.io
4. Plotly Python Graphing Library — https://plotly.com/python/
5. SQLite Documentation — https://www.sqlite.org/docs.html
6. ReportLab User Guide — https://docs.reportlab.com
