# DineSense AI — Restaurant Intelligence & Business Analytics Platform

**Tagline:** *Turning Restaurant Data Into Smarter Business Decisions.*

DineSense AI is an end-to-end, SaaS-style Business Intelligence and Data Analytics web application built with **Python, Streamlit, Plotly, Folium, PyDeck, SQLite, Scikit-learn, ReportLab, and OpenPyXL**.

---

## Key Modules (14 Pages)

1. **Home / Landing Page** — Platform overview, live dataset pulse, quick dataset upload, and navigation.
2. **Executive Dashboard** — 8 dynamic KPI cards + interactive city, rating, price tier, cuisine, and delivery charts responsive to global sidebar filters.
3. **Restaurant Explorer** — Search by name/locality, multi-filter, multi-sort, and Card/Table views.
4. **Geographic Intelligence** — Folium MarkerCluster & PyDeck 3D Hexagon maps with invalid `(0, 0)` coordinate validation.
5. **Cuisine Intelligence** — Exploded multi-cuisine presence, Top 10 / Top 20 charts, treemap, and multi-cuisine comparison.
6. **Ratings & Engagement Analysis** — Separates unrated (`0.0` / `Not rated`) restaurants from poor ratings, rating vs. votes scatter, and top/bottom rankings.
7. **Pricing & Service Analysis** — Price tier distributions, delivery & reservation adoption across tiers, and Pearson correlation matrix.
8. **Smart Insights & AI Assistant** — Rule-based insights engine, **Ask Your Data** analytics chatbot, **Competitor Intelligence** benchmarker, and **Automated Data Storytelling**.
9. **City Comparison** — Side-by-side multi-city KPI cards and comparative charts.
10. **Restaurant Segmentation** — Rule-based business segments + Scikit-learn K-Means clustering with standardized features.
11. **Data Upload & Quality Center** — CSV/Excel ingestion, automatic column alias detection, missing/duplicate/outlier audit, Data Quality Score, and cleaned CSV export.
12. **SQL Analytics** — Live SQLite query runner (`database/restaurants.db`) with 7 prebuilt analytical queries and analysis run history.
13. **Report Generator** — Downloadable PDF Executive Reports (with embedded Matplotlib charts), multi-sheet Excel workbooks, and filtered CSVs.
14. **About Project** — Objectives, architecture, workflow, limitations, and future scope.

---

## Using Real Dataset vs. Demonstration Data

- Place your real restaurant CSV/Excel file (e.g., Zomato dataset) inside `data/raw/` **or** upload it directly via the sidebar / Data Quality Center UI.
- If no user dataset is present, DineSense AI automatically generates and loads a **clearly-labeled Demonstration Dataset** (`data/raw/demo_restaurants.csv`).

---

## Installation & Running Locally

```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the Streamlit application
streamlit run app.py
```

## Running Tests

```powershell
pytest -v
```

---

## Project Structure

```text
DineSense_AI/
├── app.py                      # Main Streamlit entrypoint & navigation
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation & setup guide
├── assets/
│   ├── logo.png                # Generated brand icon
│   └── styles.css              # Dark navy glassmorphism SaaS theme
├── data/
│   ├── raw/                    # Place real CSV/Excel dataset here
│   └── processed/              # Optional processed exports
├── database/
│   └── restaurants.db          # SQLite persistence & analysis history
├── docs/
│   ├── project_report.md       # Academic B.Tech major project report (Markdown)
│   ├── DineSense_AI_Report.docx# Formatted Word academic report
│   ├── DineSense_AI_Presentation.pptx # 14-slide college presentation
│   ├── presentation_outline.md # Slide-by-slide notes
│   └── viva_qa.md              # Viva questions & answers
├── notebooks/
│   └── restaurant_analysis.ipynb # Exploratory Data Analysis notebook
├── pages/                      # 14 Streamlit modules
├── sql/
│   └── restaurant_queries.sql  # Analytical SQL query suite
├── tests/
│   └── test_dinesense.py       # Pytest verification suite
└── utils/                      # Loader, cleaning, analytics, viz, DB, insights, reports
```
