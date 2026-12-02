"""
Generate Academic B.Tech Project Deliverables for DineSense AI:
1. Architecture, Workflow & DFD Diagrams (PNG)
2. Static Visual Charts from the actual active dataset
3. Formatted Academic Project Report (docs/DineSense_AI_Report.docx + docs/project_report.md)
4. 14-Slide College Presentation (docs/DineSense_AI_Presentation.pptx)
5. Sample PDF & Excel Reports in reports/
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGB
from pptx.util import Inches as PptxInches, Pt as PptxPt

from utils.analytics import (
    compute_correlations,
    compute_kpis,
    get_city_summary,
    get_cuisine_summary,
    get_price_analysis,
    perform_kmeans_segmentation,
)
from utils.data_cleaning import clean_restaurant_data
from utils.data_loader import load_default_dataset
from utils.database import sync_dataframe_to_sqlite
from utils.insights_engine import generate_smart_insights
from utils.report_utils import export_excel_bytes, generate_pdf_report_bytes
from utils.visualizations import export_static_charts_for_reports


DOCS_DIR = PROJECT_ROOT / "docs"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
DB_PATH = PROJECT_ROOT / "database" / "restaurants.db"


def _draw_box(ax, x, y, w, h, title, subtitle, edge="#06B6D4", fill="#111827"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.04", linewidth=1.8, edgecolor=edge, facecolor=fill)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center", fontsize=10, fontweight="bold", color="#F8FAFC")
    ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=7.8, color="#94A3B8")


def generate_architecture_diagrams() -> tuple[Path, Path]:
    """Create crisp System Architecture & Data Flow diagrams as PNG images."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. System Architecture Diagram
    fig, ax = plt.subplots(figsize=(10.5, 5.2), facecolor="#0B1020")
    ax.set_facecolor("#0B1020")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    ax.text(5.0, 4.88, "DineSense AI — Layered System Architecture", ha="center", fontsize=14, fontweight="bold", color="#38BDF8")

    _draw_box(ax, 0.4, 3.3, 2.6, 1.0, "1. Data Ingestion Layer", "CSV / Excel Upload + Alias Mapper\n(utils/data_loader.py)", edge="#06B6D4")
    _draw_box(ax, 3.7, 3.3, 2.6, 1.0, "2. Cleaning & Quality", "Deduplication, Unrated Flag, Coords\n(utils/data_cleaning.py)", edge="#3B82F6")
    _draw_box(ax, 7.0, 3.3, 2.6, 1.0, "3. SQLite Persistence", "restaurants + cuisines + history\n(database/restaurants.db)", edge="#8B5CF6")

    _draw_box(ax, 0.4, 1.65, 2.9, 1.05, "4. Analytics & ML Engine", "KPIs, City/Cuisine Aggs, K-Means\n(utils/analytics.py)", edge="#10B981")
    _draw_box(ax, 3.55, 1.65, 2.9, 1.05, "5. Smart Insights & Chatbot", "Rule Insights, Q&A Bot, Storytelling\n(utils/insights_engine.py)", edge="#EC4899")
    _draw_box(ax, 6.7, 1.65, 2.9, 1.05, "6. Visualization & Exports", "Plotly, Folium, PyDeck, PDF/XLSX\n(visualizations & report_utils)", edge="#F59E0B")

    _draw_box(ax, 1.2, 0.25, 7.6, 0.85, "7. Streamlit Glassmorphism UI (14 Interactive Modules)", "Home · Dashboard · Explorer · Geo · Cuisine · Ratings · Pricing · Insights · City · Clustering · Quality · SQL · Reports", edge="#22D3EE", fill="#1E293B")

    arrow_kw = dict(arrowstyle="->", color="#67E8F9", lw=1.8)
    ax.annotate("", xy=(3.68, 3.8), xytext=(3.02, 3.8), arrowprops=arrow_kw)
    ax.annotate("", xy=(6.98, 3.8), xytext=(6.32, 3.8), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.0, 2.75), xytext=(5.0, 3.25), arrowprops=arrow_kw)
    ax.annotate("", xy=(1.85, 2.75), xytext=(4.3, 3.25), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.15, 2.75), xytext=(7.8, 3.25), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.0, 1.13), xytext=(5.0, 1.62), arrowprops=arrow_kw)

    arch_path = DOCS_DIR / "architecture_diagram.png"
    fig.tight_layout()
    fig.savefig(arch_path, dpi=180)
    plt.close(fig)

    # 2. Data Flow / Workflow Diagram
    fig, ax = plt.subplots(figsize=(10.5, 3.6), facecolor="#0B1020")
    ax.set_facecolor("#0B1020")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.6)
    ax.axis("off")
    ax.text(5.0, 3.25, "DineSense AI — End-to-End Data Flow Pipeline (DFD)", ha="center", fontsize=13.5, fontweight="bold", color="#A78BFA")

    steps = [
        (0.3, "Raw CSV / Excel", "User Upload or\nDefault Dataset", "#06B6D4"),
        (2.25, "Schema & Clean", "Alias Map, Dedup,\n0.0 & Coords Audit", "#3B82F6"),
        (4.2, "SQLite & Cache", "Normalized Tables\n& History Log", "#8B5CF6"),
        (6.15, "BI & ML Engine", "KPIs, Correlations,\nK-Means, Q&A Bot", "#10B981"),
        (8.1, "Actionable Output", "Interactive UI,\nPDF, Excel & CSV", "#F59E0B"),
    ]
    for i, (x, t, s, col) in enumerate(steps):
        _draw_box(ax, x, 1.15, 1.65, 1.25, t, s, edge=col)
        if i < len(steps) - 1:
            ax.annotate("", xy=(steps[i + 1][0] - 0.04, 1.77), xytext=(x + 1.68, 1.77), arrowprops=arrow_kw)

    dfd_path = DOCS_DIR / "workflow_diagram.png"
    fig.tight_layout()
    fig.savefig(dfd_path, dpi=180)
    plt.close(fig)
    return arch_path, dfd_path


def write_markdown_and_docx_report(
    kpis: dict,
    report_meta,
    city_df,
    cuisine_df,
    price_df,
    insights: dict,
    loaded,
    arch_path: Path,
    dfd_path: Path,
    chart_paths: dict[str, Path],
) -> None:
    """Create the 24-section academic project report in both Markdown and DOCX formats."""
    source_label = f"{loaded.source_name} ({'Demonstration Dataset' if loaded.is_demo_data else 'User Dataset'})"
    top_city = city_df.iloc[0]["city"] if not city_df.empty else "N/A"
    top_city_cnt = int(city_df.iloc[0]["restaurant_count"]) if not city_df.empty else 0
    top_cuisine = cuisine_df.iloc[0]["cuisine"] if not cuisine_df.empty else "N/A"
    top_cuisine_cnt = int(cuisine_df.iloc[0]["restaurant_count"]) if not cuisine_df.empty else 0

    sections = [
        ("1. Abstract",
         f"DineSense AI is an end-to-end Restaurant Intelligence and Business Analytics Platform built to transform raw restaurant directory data into strategic operational and market decisions. Using an interactive 14-module Streamlit application backed by Pandas, NumPy, SQLite, Plotly, Folium, PyDeck, Scikit-learn, ReportLab, and OpenPyXL, the platform automates schema mapping, data cleaning, quality scoring, SQL querying, K-Means segmentation, rule-based insight generation, and grounded Q&A. Evaluated on {source_label} ({kpis['total_restaurants']:,} cleaned outlets across {kpis['total_cities']:,} cities and {kpis['total_cuisines']:,} cuisines), the system achieved a Data Quality Score of {report_meta.quality_score}/100 while preserving zero-hallucination analytical integrity."),
        ("2. Introduction",
         "The food-service and online food-delivery ecosystem generates vast directory datasets capturing outlet locations, cuisine assortments, pricing tiers, service capabilities, and customer ratings. However, raw datasets frequently exhibit structural inconsistencies—such as unrated 0.0 entries, missing values, multi-cuisine comma strings, invalid GPS coordinates, and duplicate rows—that distort naive spreadsheet summaries. DineSense AI bridges the gap between raw data engineering and executive decision-making through a unified SaaS-style Business Intelligence workspace."),
        ("3. Problem Statement",
         "Decision-makers in hospitality startups, franchise groups, and aggregator platforms face four recurring pain points: (1) manual cleaning of inconsistent CSV schemas; (2) downward rating bias caused by treating unrated 0.0 restaurants as poor performers; (3) inability to map noisy coordinate datasets or compare multi-cuisine offerings accurately; and (4) lack of self-service SQL, natural-language querying, and instant board-ready PDF/Excel exports."),
        ("4. Objectives",
         "• Automate CSV/Excel ingestion with flexible column alias recognition.\n• Separate unrated outlets (0.0 / 'Not rated') from poor ratings and flag invalid (0,0) coordinates.\n• Compute dynamic KPIs, city benchmarks, cuisine rankings, and price-service associations.\n• Provide interactive Folium/PyDeck maps, SQLite SQL analytics, and Scikit-learn K-Means segmentation.\n• Deliver a zero-hallucination Ask-Your-Data chatbot, Competitor Intelligence benchmarker, and PDF/Excel/CSV report exports."),
        ("5. Scope",
         "The platform covers cross-sectional restaurant directory analytics across 14 interactive pages: Home, Executive Dashboard, Restaurant Explorer, Geographic Intelligence, Cuisine Intelligence, Ratings & Engagement, Pricing & Services, City Comparison, Restaurant Segmentation, Smart Insights & Chatbot, Data Upload & Quality Center, SQL Analytics, Report Generator, and About Project."),
        ("6. Literature Review",
         "Modern Business Intelligence frameworks emphasize self-service analytics, automated data profiling, and visual storytelling (Few, 2012; Kimball & Ross, 2013). Research on restaurant aggregator platforms shows that rating distributions, vote volumes, and service availability (online delivery and table reservations) exhibit strong skew and multi-collinearity, requiring log-transformations prior to centroid-based clustering (Jain, 2010) and careful separation of unrated cold-start listings."),
        ("7. Existing System",
         "Traditional workflows rely on static spreadsheets or isolated Jupyter notebooks. Spreadsheets lack reproducible SQL persistence, interactive map clustering, and automated PDF generation, while raw scripts are inaccessible to non-technical hospitality managers during live demonstrations or operational reviews."),
        ("8. Proposed System",
         "DineSense AI unifies a modular Python analytics backend (`utils/`) with a dark-navy glassmorphism Streamlit frontend (`pages/`), an embedded SQLite relational store (`database/restaurants.db`), and automated ReportLab/OpenPyXL document generators—ensuring every KPI, insight, and chatbot response is dynamically calculated from the active dataset."),
        ("9. Functional Requirements",
         "• FR1: Upload and parse CSV/Excel files with encoding fallbacks and column alias detection.\n• FR2: Clean duplicates, standardize text/boolean flags, validate coordinates, and compute a Data Quality Score.\n• FR3: Persist cleaned records, normalized cuisines, and run history in SQLite.\n• FR4: Filter dynamically by Country, City, Cuisine, Rating, Price Range, Delivery, and Table Booking.\n• FR5: Execute read-only SQL queries, K-Means clustering, grounded Q&A chatbot, and PDF/Excel/CSV exports."),
        ("10. Non-Functional Requirements",
         "• Reliability: Graceful degradation when optional columns are missing.\n• Security: Read-only SQL validation blocking DDL/DML mutations.\n• Usability: Responsive glassmorphism SaaS layout with clear empty states and tooltips.\n• Transparency: Explicit sample sizes, demo-data badges, and non-causal correlation disclaimers."),
        ("11. Hardware and Software Requirements",
         "• Hardware: Dual-core/Quad-core CPU (x64), 8 GB RAM minimum, 500 MB free disk space.\n• Software: Windows/Linux/macOS, Python 3.10+ (verified on Python 3.14.8), Streamlit, Pandas, NumPy, Plotly, Folium, PyDeck, Scikit-learn, SQLite3, ReportLab, OpenPyXL, python-docx, python-pptx, Pytest."),
        ("12. System Architecture",
         "DineSense AI follows a 7-layer modular architecture: (1) Data Ingestion & Alias Mapper, (2) Data Cleaning & Quality Scorecard, (3) SQLite Persistence Layer, (4) Core Analytics & K-Means Engine, (5) Smart Insights & Grounded Chatbot, (6) Plotly/Folium/ReportLab Output Layer, and (7) Streamlit 14-Page UI."),
        ("13. Data Flow Diagram (DFD)",
         "Level-0/Level-1 Data Flow moves sequentially from Raw CSV/Excel Ingestion -> Canonical Mapping & Cleaning -> SQLite Normalization (`restaurants` & `restaurant_cuisines`) -> Dynamic Filtering & Aggregation -> Visual Dashboards, Insights, and Exported PDF/Excel Artifacts."),
        ("14. Use Case Diagram",
         "Primary Actors: Business Analyst, Restaurant Owner/Manager, and Academic Evaluator. Key Use Cases: Upload Dataset, Audit Data Quality, Explore Executive KPIs, Filter Geographic Clusters, Compare Cities/Competitors, Run SQL Queries, Ask Analytics Chatbot, and Export Executive PDF/Excel Reports."),
        ("15. Database Design",
         "SQLite (`database/restaurants.db`) stores three tables:\n• `restaurants`: Cleaned outlet-level records with `row_idx`, standardized flags (`is_rated`, `has_valid_coords`), ratings, votes, and costs.\n• `restaurant_cuisines`: Normalized 1-to-many mapping (`row_idx`, `cuisine`) enabling accurate SQL `GROUP BY` cuisine queries.\n• `analysis_history`: Audit log recording `analyzed_at`, `source_name`, `row_count`, `avg_rating`, and `quality_score`."),
        ("16. Data Cleaning Methodology",
         f"Applied to {source_label}: Initial rows = {report_meta.initial_rows:,}; Duplicates removed = {report_meta.duplicates_removed:,}; Final rows = {report_meta.final_rows:,}; Rated vs Unrated separated = {report_meta.rated_restaurants:,} vs {report_meta.unrated_restaurants:,}; Invalid coordinates flagged = {report_meta.invalid_coordinates_flagged:,}; Composite Data Quality Score = {report_meta.quality_score}/100."),
        ("17. Exploratory Data Analysis",
         f"Across {kpis['total_restaurants']:,} cleaned restaurants, {top_city} leads city supply with {top_city_cnt:,} outlets, and {top_cuisine} is the most prevalent cuisine ({top_cuisine_cnt:,} outlets). Rated outlets average {kpis['avg_rating']}/5.0 across {kpis['total_votes']:,} cumulative votes. Online delivery is offered by {kpis['online_delivery_pct']}% of outlets while table booking stands at {kpis['table_booking_pct']}%."),
        ("18. SQL Implementation",
         "Seven analytical SQL queries in `sql/restaurant_queries.sql` benchmark top cities, normalized cuisines, price-tier service adoption, delivery vs. non-delivery ratings, table booking tiers, and minimum-vote top restaurants. An interactive read-only SQL editor allows ad-hoc `SELECT`/`WITH` exploration."),
        ("19. Dashboard Implementation",
         "Implemented across 14 dedicated modules under `pages/` styled via `assets/styles.css`. Features include responsive 8-card KPI headers, Plotly dark-theme visualizations, Folium MarkerCluster & PyDeck 3D Hexagon maps, Card/Table Restaurant Explorer, Competitor Intelligence benchmarker, and live chat UI."),
        ("20. Results and Discussion",
         "Automated findings generated on the active dataset:\n" + "\n".join([f"• {s.replace('**', '')}" for s in insights["positive_insights"] + insights["business_opportunities"]])),
        ("21. Limitations",
         "• Cross-sectional dataset without date/time columns—time-series revenue or demand forecasting is intentionally omitted.\n• Multi-currency raw `Average Cost for Two` values must be compared within a single currency or via normalized `Price Range` (1–4).\n• Unsupervised K-Means clustering segments outlets descriptively rather than predicting future ratings."),
        ("22. Future Scope",
         "• Live integration with restaurant POS and delivery aggregator APIs.\n• Transformer-based NLP sentiment extraction from customer text reviews.\n• Geospatial catchment-area white-space scoring using demographic overlays."),
        ("23. Conclusion",
         f"DineSense AI successfully delivers a production-grade Restaurant Intelligence & Business Analytics Platform. Verified across {kpis['total_restaurants']:,} records and automated unit/integration tests, it enables analysts and hospitality stakeholders to turn raw directory data into reliable, exportable business decisions."),
        ("24. References",
         "1. McKinney, W. (2022). Python for Data Analysis (3rd ed.). O'Reilly Media.\n2. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR 12.\n3. Streamlit Documentation — https://docs.streamlit.io\n4. Plotly Python Graphing Library — https://plotly.com/python/\n5. SQLite Documentation — https://www.sqlite.org/docs.html\n6. ReportLab User Guide — https://docs.reportlab.com"),
    ]

    # Write Markdown report
    md_lines = ["# DineSense AI — Final-Year B.Tech Major Project Report", ""]
    for title, body in sections:
        md_lines.append(f"## {title}")
        md_lines.append("")
        md_lines.append(body)
        md_lines.append("")
    (DOCS_DIR / "project_report.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Write DOCX report
    doc = Document()
    title_p = doc.add_heading("DineSense AI", level=0)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p = doc.add_paragraph("Restaurant Intelligence & Business Analytics Platform\nTurning Restaurant Data Into Smarter Business Decisions\n\nFinal-Year B.Tech Major Project Report")
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    for title, body in sections:
        h = doc.add_heading(title, level=1)
        for run in h.runs:
            run.font.color.rgb = RGBColor(30, 58, 138)
        for para in body.split("\n"):
            p = doc.add_paragraph(para)
            p.paragraph_format.space_after = Pt(4)

        if title.startswith("12.") and arch_path.exists():
            doc.add_picture(str(arch_path), width=Inches(6.2))
        elif title.startswith("13.") and dfd_path.exists():
            doc.add_picture(str(dfd_path), width=Inches(6.2))
        elif title.startswith("17."):
            for k in ("top_cities", "top_cuisines", "rating_dist", "price_analysis"):
                if k in chart_paths and chart_paths[k].exists():
                    doc.add_picture(str(chart_paths[k]), width=Inches(5.8))

    doc.save(DOCS_DIR / "DineSense_AI_Report.docx")


def build_pptx_presentation(
    kpis: dict,
    report_meta,
    city_df,
    cuisine_df,
    insights: dict,
    loaded,
    arch_path: Path,
    chart_paths: dict[str, Path],
) -> Path:
    """Create a 14-slide dark-navy & cyan/purple themed college PPTX presentation."""
    prs = Presentation()
    prs.slide_width = PptxInches(13.333)
    prs.slide_height = PptxInches(7.5)
    blank_layout = prs.slide_layouts[6]

    BG = PptxRGB(11, 16, 32)
    CARD_BG = PptxRGB(17, 24, 39)
    CYAN = PptxRGB(34, 211, 238)
    PURPLE = PptxRGB(167, 139, 250)
    WHITE = PptxRGB(248, 250, 252)
    MUTED = PptxRGB(203, 213, 225)

    def _style_slide(slide, title: str, subtitle: str = ""):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = BG

        tb = slide.shapes.add_textbox(PptxInches(0.65), PptxInches(0.35), PptxInches(12.0), PptxInches(0.8))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = PptxPt(28)
        p.font.bold = True
        p.font.color.rgb = CYAN
        if subtitle:
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.size = PptxPt(13)
            p2.font.color.rgb = PURPLE

    def _add_bullets(slide, bullets: list[str], left=0.7, top=1.35, width=11.8, height=5.5, font_size=17):
        shape = slide.shapes.add_shape(1, PptxInches(left), PptxInches(top), PptxInches(width), PptxInches(height))
        shape.fill.solid()
        shape.fill.fore_color.rgb = CARD_BG
        shape.line.color.rgb = PptxRGB(51, 65, 85)
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = PptxInches(0.35)
        tf.margin_top = PptxInches(0.28)
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"•  {b}"
            p.font.size = PptxPt(font_size)
            p.font.color.rgb = MUTED
            p.space_after = PptxPt(10)

    # Slide 1: Title
    s1 = prs.slides.add_slide(blank_layout)
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = BG
    tb = s1.shapes.add_textbox(PptxInches(1.0), PptxInches(2.0), PptxInches(11.3), PptxInches(3.6))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "DineSense AI"
    p.font.size = PptxPt(52)
    p.font.bold = True
    p.font.color.rgb = CYAN
    p2 = tf.add_paragraph()
    p2.text = "Restaurant Intelligence & Business Analytics Platform"
    p2.font.size = PptxPt(26)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p3 = tf.add_paragraph()
    p3.text = "\nTurning Restaurant Data Into Smarter Business Decisions\nFinal-Year B.Tech Major Project Presentation"
    p3.font.size = PptxPt(18)
    p3.font.color.rgb = PURPLE

    # Slide 2: Introduction
    s2 = prs.slides.add_slide(blank_layout)
    _style_slide(s2, "Introduction", "Why Restaurant Business Intelligence Matters")
    _add_bullets(s2, [
        "Food-service markets rely heavily on digital discovery, customer ratings, pricing tiers, and online delivery.",
        "Raw restaurant directory datasets contain thousands of noisy multi-cuisine, multi-city, and unrated records.",
        "DineSense AI transforms raw CSV/Excel restaurant files into an interactive SaaS-style BI workspace.",
        "Combines automated data quality auditing, SQLite analytics, ML segmentation, and executive PDF/Excel exports.",
    ])

    # Slide 3: Problem Statement
    s3 = prs.slides.add_slide(blank_layout)
    _style_slide(s3, "Problem Statement", "Challenges in Conventional Restaurant Data Analysis")
    _add_bullets(s3, [
        "Unrated Bias: Mixing 0.0 ('Not rated') entries into mean calculations artificially lowers city & cuisine scores.",
        "Noisy Schemas: Varying CSV column names, whitespace casing issues, and duplicate restaurant listings.",
        "Invalid Geospatial Data: Missing or (0, 0) coordinates break standard map plots without validation.",
        "Multi-Value Cuisines: Comma-separated cuisine lists prevent accurate single-cuisine market share analysis.",
        "Lack of Self-Service Tools: Static spreadsheets cannot run SQL, K-Means clustering, or live Q&A.",
    ])

    # Slide 4: Objectives
    s4 = prs.slides.add_slide(blank_layout)
    _style_slide(s4, "Project Objectives", "Core Engineering & Analytical Goals")
    _add_bullets(s4, [
        "Build a resilient CSV/Excel ingestion pipeline with automatic column-alias detection.",
        "Compute a transparent Data Quality Score (completeness, uniqueness, coordinate & rating validity).",
        "Provide 14 interactive BI modules covering KPIs, Explorer, Geo Maps, Cuisines, Pricing & City Benchmarks.",
        "Integrate SQLite persistence with a read-only SQL Analytics engine and run-history tracking.",
        "Deliver zero-hallucination Smart Insights, Ask-Your-Data Chatbot, Competitor Benchmarker & PDF/Excel Reports.",
    ])

    # Slide 5: Dataset Overview
    s5 = prs.slides.add_slide(blank_layout)
    _style_slide(s5, "Dataset Overview", f"Active Source: {loaded.source_name} ({'Demo Mode' if loaded.is_demo_data else 'User Dataset'})")
    _add_bullets(s5, [
        f"Total Cleaned Restaurants: {kpis['total_restaurants']:,} (from {report_meta.initial_rows:,} raw records).",
        f"Geographic Coverage: {kpis['total_cities']:,} cities | Distinct Cuisines: {kpis['total_cuisines']:,}.",
        f"Ratings Split: {kpis['rated_count']:,} rated outlets (Avg {kpis['avg_rating']}/5.0) vs. {kpis['unrated_count']:,} unrated (0.0).",
        f"Engagement & Services: {kpis['total_votes']:,} total votes | {kpis['online_delivery_pct']}% delivery | {kpis['table_booking_pct']}% booking.",
    ])

    # Slide 6: Technology Stack
    s6 = prs.slides.add_slide(blank_layout)
    _style_slide(s6, "Technology Stack", "Modern Python Data & BI Ecosystem")
    _add_bullets(s6, [
        "Frontend UI: Streamlit Multipage Navigation + Custom Dark-Navy Glassmorphism CSS.",
        "Data Processing: Python 3.14, Pandas, NumPy for vectorized transformations and cleaning.",
        "Visualizations & Maps: Plotly (interactive), Folium MarkerCluster, PyDeck 3D Hexagons, Matplotlib & Seaborn.",
        "Database & ML: SQLite3 (relational tables + SQL engine) and Scikit-learn (StandardScaler + KMeans).",
        "Reporting & Testing: ReportLab (PDF), OpenPyXL (Excel), python-docx, python-pptx, and Pytest.",
    ])

    # Slide 7: Architecture
    s7 = prs.slides.add_slide(blank_layout)
    _style_slide(s7, "System Architecture", "7-Layer Modular Pipeline")
    if arch_path.exists():
        s7.shapes.add_picture(str(arch_path), PptxInches(0.9), PptxInches(1.3), width=PptxInches(11.5))

    # Slide 8: Data Cleaning
    s8 = prs.slides.add_slide(blank_layout)
    _style_slide(s8, "Data Cleaning & Quality Center", f"Composite Data Quality Score: {report_meta.quality_score}/100")
    _add_bullets(s8, [
        f"Deduplication: Removed {report_meta.duplicates_removed:,} duplicate records by Restaurant ID / address.",
        f"Unrated Isolation: Flagged {report_meta.unrated_restaurants:,} unrated (0.0) rows via `is_rated` boolean.",
        f"Coordinate Integrity: Flagged {report_meta.invalid_coordinates_flagged:,} missing or (0, 0) coordinates for map safety.",
        "Standardization: Trimmed whitespace, normalized City title-case, standardized Yes/No service flags.",
        "Outlier Audit: Flagged statistical IQR outliers on cost and votes without deleting legitimate top outlets.",
    ])

    # Slide 9: Exploratory Analysis (Charts)
    s9 = prs.slides.add_slide(blank_layout)
    _style_slide(s9, "Exploratory Data Analysis", "City Market Concentration & Top Cuisines")
    if "top_cities" in chart_paths:
        s9.shapes.add_picture(str(chart_paths["top_cities"]), PptxInches(0.55), PptxInches(1.5), width=PptxInches(6.0))
    if "top_cuisines" in chart_paths:
        s9.shapes.add_picture(str(chart_paths["top_cuisines"]), PptxInches(6.75), PptxInches(1.5), width=PptxInches(6.0))

    # Slide 10: Dashboard & Modules
    s10 = prs.slides.add_slide(blank_layout)
    _style_slide(s10, "Interactive Dashboard & 14 Modules", "SaaS-Grade Business Intelligence Experience")
    _add_bullets(s10, [
        "Executive Dashboard: 8 live KPI cards + responsive sidebar filters (Country, City, Cuisine, Rating, Price, Service).",
        "Restaurant Explorer: Real-time search, multi-column sorting, and toggleable Card / Table views.",
        "Geographic Intelligence: Interactive Folium MarkerCluster and PyDeck 3D Hexagon density maps.",
        "SQL Analytics: 7 prebuilt analytical SQL queries + live read-only SELECT editor against SQLite.",
        "Report Generator: One-click downloadable PDF Executive Reports, Excel workbooks, and filtered CSVs.",
    ])

    # Slide 11: Analytical Results (Rating & Price Charts)
    s11 = prs.slides.add_slide(blank_layout)
    _style_slide(s11, "Analytical Results", "Rating Distribution, Pricing Tiers & K-Means Clustering")
    if "rating_dist" in chart_paths:
        s11.shapes.add_picture(str(chart_paths["rating_dist"]), PptxInches(0.55), PptxInches(1.5), width=PptxInches(6.0))
    if "price_analysis" in chart_paths:
        s11.shapes.add_picture(str(chart_paths["price_analysis"]), PptxInches(6.75), PptxInches(1.5), width=PptxInches(6.0))

    # Slide 12: Business Recommendations & Smart Insights
    s12 = prs.slides.add_slide(blank_layout)
    _style_slide(s12, "Smart Insights & Business Recommendations", "Data-Backed Findings & Ask-Your-Data AI")
    rec_bullets = [s.replace("**", "") for s in (insights["positive_insights"][:2] + insights["business_opportunities"][:2] + insights["improvement_areas"][:1])]
    rec_bullets.append("Ask Your Data Chatbot & Competitor Intelligence provide instant verified answers without hallucinations.")
    _add_bullets(s12, rec_bullets, font_size=15)

    # Slide 13: Conclusion & Future Scope
    s13 = prs.slides.add_slide(blank_layout)
    _style_slide(s13, "Conclusion & Future Scope", "Summary, Limitations & Next Steps")
    _add_bullets(s13, [
        "Conclusion: DineSense AI delivers an accurate, modular, and visually polished BI platform tested end-to-end.",
        "Limitations: Cross-sectional snapshot (no timestamps for time-series forecasting); multi-currency raw costs.",
        "Future Scope 1: Real-time POS and food-aggregator API connectors for live streaming updates.",
        "Future Scope 2: NLP sentiment analysis on full customer review text and catchment-area demand scoring.",
    ])

    # Slide 14: Thank You
    s14 = prs.slides.add_slide(blank_layout)
    s14.background.fill.solid()
    s14.background.fill.fore_color.rgb = BG
    tb14 = s14.shapes.add_textbox(PptxInches(1.2), PptxInches(2.4), PptxInches(10.9), PptxInches(2.8))
    tf14 = tb14.text_frame
    p = tf14.paragraphs[0]
    p.text = "Thank You!"
    p.font.size = PptxPt(54)
    p.font.bold = True
    p.font.color.rgb = CYAN
    p2 = tf14.add_paragraph()
    p2.text = "DineSense AI — Turning Restaurant Data Into Smarter Business Decisions\n\nQuestions & Live Application Demonstration"
    p2.font.size = PptxPt(22)
    p2.font.color.rgb = WHITE

    out_pptx = DOCS_DIR / "DineSense_AI_Presentation.pptx"
    prs.save(out_pptx)
    return out_pptx


def main() -> None:
    loaded = load_default_dataset(PROJECT_ROOT)
    cleaned_df, report_meta = clean_restaurant_data(loaded.mapped_df)
    sync_dataframe_to_sqlite(cleaned_df, DB_PATH, loaded.source_name, report_meta.quality_score, loaded.is_demo_data)

    kpis = compute_kpis(cleaned_df)
    city_df = get_city_summary(cleaned_df)
    cuisine_df = get_cuisine_summary(cleaned_df)
    price_df = get_price_analysis(cleaned_df)
    insights = generate_smart_insights(cleaned_df, report_meta)

    arch_path, dfd_path = generate_architecture_diagrams()
    chart_paths = export_static_charts_for_reports(cleaned_df, CHARTS_DIR)

    write_markdown_and_docx_report(
        kpis, report_meta, city_df, cuisine_df, price_df, insights, loaded, arch_path, dfd_path, chart_paths
    )
    pptx_path = build_pptx_presentation(
        kpis, report_meta, city_df, cuisine_df, insights, loaded, arch_path, chart_paths
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "DineSense_AI_Sample_Report.pdf").write_bytes(
        generate_pdf_report_bytes(cleaned_df, loaded.source_name, loaded.is_demo_data, report_meta)
    )
    (REPORTS_DIR / "DineSense_AI_Sample_Analytics.xlsx").write_bytes(
        export_excel_bytes(cleaned_df, report_meta)
    )
    print(f"Built DOCX, MD, PPTX ({pptx_path.name}), Diagrams, Charts, PDF, and Excel successfully!")


if __name__ == "__main__":
    main()
