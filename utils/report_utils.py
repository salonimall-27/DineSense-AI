"""
Report & Export Utilities for DineSense AI.

Generates downloadable PDF executive reports (via ReportLab with embedded
static Matplotlib charts), multi-sheet Excel workbooks (via OpenPyXL),
and clean CSV exports strictly from the active filtered dataset.
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
import tempfile
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from utils.analytics import (
    compute_kpis,
    get_city_summary,
    get_cuisine_summary,
    get_price_analysis,
)
from utils.data_cleaning import CleaningReport
from utils.insights_engine import generate_smart_insights
from utils.visualizations import export_static_charts_for_reports


def export_csv_bytes(df: pd.DataFrame) -> bytes:
    """Return UTF-8 CSV bytes for download."""
    return df.to_csv(index=False).encode("utf-8")


def export_excel_bytes(
    df: pd.DataFrame,
    cleaning_report: CleaningReport | None = None,
) -> bytes:
    """Generate a multi-sheet formatted Excel workbook containing data, KPIs, City & Cuisine summaries."""
    buf = BytesIO()
    kpis = compute_kpis(df)
    city_df = get_city_summary(df)
    cuisine_df = get_cuisine_summary(df, top_n=30)
    price_df = get_price_analysis(df)

    kpi_rows = [
        ("Total Restaurants", kpis["total_restaurants"]),
        ("Total Cities", kpis["total_cities"]),
        ("Total Unique Cuisines", kpis["total_cuisines"]),
        ("Rated Restaurants", kpis["rated_count"]),
        ("Unrated Restaurants", kpis["unrated_count"]),
        ("Average Rating (Rated Only)", kpis["avg_rating"] if kpis["avg_rating"] is not None else "N/A"),
        ("Total Votes", kpis["total_votes"]),
        ("Online Delivery (%)", kpis["online_delivery_pct"] if kpis["online_delivery_pct"] is not None else "N/A"),
        ("Table Booking (%)", kpis["table_booking_pct"] if kpis["table_booking_pct"] is not None else "N/A"),
    ]
    if cleaning_report:
        kpi_rows.extend([
            ("Data Quality Score", f"{cleaning_report.quality_score}/100"),
            ("Duplicates Removed", cleaning_report.duplicates_removed),
        ])

    kpi_df = pd.DataFrame(kpi_rows, columns=["Metric", "Value"])

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        kpi_df.to_excel(writer, sheet_name="Executive_KPIs", index=False)
        if not city_df.empty:
            city_df.to_excel(writer, sheet_name="City_Summary", index=False)
        if not cuisine_df.empty:
            cuisine_df.to_excel(writer, sheet_name="Top_Cuisines", index=False)
        if not price_df.empty:
            price_df.to_excel(writer, sheet_name="Price_Analysis", index=False)
        df.to_excel(writer, sheet_name="Filtered_Restaurants", index=False)

    buf.seek(0)
    return buf.getvalue()


def _strip_md_bold(text: str) -> str:
    return text.replace("**", "")


def generate_pdf_report_bytes(
    df: pd.DataFrame,
    source_name: str,
    is_demo_data: bool,
    cleaning_report: CleaningReport | None = None,
) -> bytes:
    """Build a polished executive PDF report using ReportLab and actual dataset results."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DineTitle", parent=styles["Title"], fontSize=20, textColor=colors.HexColor("#0F172A"), spaceAfter=6
    )
    h2_style = ParagraphStyle(
        "DineH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#1E3A8A"), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "DineBody", parent=styles["BodyText"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1E293B")
    )

    kpis = compute_kpis(df)
    insights = generate_smart_insights(df, cleaning_report)
    city_df = get_city_summary(df).head(8)
    cuisine_df = get_cuisine_summary(df, top_n=8)

    story: list = []
    story.append(Paragraph("DineSense AI — Restaurant Intelligence Report", title_style))
    badge = " [DEMONSTRATION DATASET]" if is_demo_data else ""
    story.append(Paragraph(
        f"<b>Source:</b> {source_name}{badge} &nbsp;|&nbsp; "
        f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        body_style,
    ))
    story.append(Spacer(1, 10))

    # 1. Executive Summary & KPI Table
    story.append(Paragraph("1. Executive Summary & Key Performance Indicators", h2_style))
    kpi_table_data = [
        ["Metric", "Value", "Metric", "Value"],
        ["Total Restaurants", f"{kpis['total_restaurants']:,}", "Total Cities", f"{kpis['total_cities']:,}"],
        ["Total Cuisines", f"{kpis['total_cuisines']:,}", "Average Rating", f"{kpis['avg_rating'] or 'N/A'} / 5.0"],
        ["Rated / Unrated", f"{kpis['rated_count']:,} / {kpis['unrated_count']:,}", "Total Customer Votes", f"{kpis['total_votes']:,}"],
        ["Online Delivery", f"{kpis['online_delivery_pct'] or 'N/A'}%", "Table Booking", f"{kpis['table_booking_pct'] or 'N/A'}%"],
    ]
    tbl = Table(kpi_table_data, colWidths=[1.6 * inch, 1.45 * inch, 1.7 * inch, 1.45 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 8))

    # 2. Data Cleaning Summary
    if cleaning_report:
        story.append(Paragraph("2. Data Cleaning & Quality Summary", h2_style))
        story.append(Paragraph(
            f"<b>Data Quality Score:</b> {cleaning_report.quality_score}/100 &nbsp;|&nbsp; "
            f"<b>Initial Rows:</b> {cleaning_report.initial_rows:,} &nbsp;|&nbsp; "
            f"<b>Cleaned Rows:</b> {cleaning_report.final_rows:,} &nbsp;|&nbsp; "
            f"<b>Duplicates Removed:</b> {cleaning_report.duplicates_removed:,} &nbsp;|&nbsp; "
            f"<b>Invalid Coords Flagged:</b> {cleaning_report.invalid_coordinates_flagged:,}",
            body_style,
        ))

    # 3. City & Cuisine Tables
    if not city_df.empty:
        story.append(Paragraph("3. Top City Markets", h2_style))
        city_rows = [["City", "Outlets", "Avg Rating", "Total Votes", "Delivery %"]]
        for _, r in city_df.iterrows():
            city_rows.append([
                str(r["city"]),
                f"{int(r['restaurant_count']):,}",
                f"{r['avg_rating']:.2f}" if pd.notna(r["avg_rating"]) else "N/A",
                f"{int(r['total_votes']):,}",
                f"{r['online_delivery_pct']:.1f}%" if pd.notna(r["online_delivery_pct"]) else "N/A",
            ])
        ct = Table(city_rows, colWidths=[1.8 * inch, 1.0 * inch, 1.1 * inch, 1.2 * inch, 1.1 * inch])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(ct)

    if not cuisine_df.empty:
        story.append(Paragraph("4. Top Cuisines", h2_style))
        c_rows = [["Cuisine", "Outlets", "Share %", "Avg Rating", "Total Votes"]]
        for _, r in cuisine_df.iterrows():
            c_rows.append([
                str(r["cuisine"]),
                f"{int(r['restaurant_count']):,}",
                f"{r['share_pct']:.1f}%",
                f"{r['avg_rating']:.2f}" if pd.notna(r["avg_rating"]) else "N/A",
                f"{int(r['total_votes']):,}",
            ])
        cuit = Table(c_rows, colWidths=[1.9 * inch, 1.0 * inch, 1.0 * inch, 1.1 * inch, 1.2 * inch])
        cuit.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4C1D95")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(cuit)

    # 4. Embedded Visual Charts (must keep tmpdir alive until doc.build completes)
    with tempfile.TemporaryDirectory() as tmpdir:
        chart_paths = export_static_charts_for_reports(df, Path(tmpdir))
        if chart_paths:
            story.append(Paragraph("5. Visual Analytics Snapshot", h2_style))
            for key in ("top_cities", "top_cuisines", "rating_dist", "price_analysis"):
                if key in chart_paths:
                    story.append(Image(str(chart_paths[key]), width=6.2 * inch, height=3.3 * inch))
                    story.append(Spacer(1, 6))

        # 5. Findings, Recommendations & Conclusion
        story.append(Paragraph("6. Key Findings & Business Recommendations", h2_style))
        for item in insights["positive_insights"] + insights["business_opportunities"] + insights["improvement_areas"]:
            story.append(Paragraph(f"• {_strip_md_bold(item)}", body_style))
            story.append(Spacer(1, 3))

        if insights["data_quality_warnings"]:
            story.append(Paragraph("7. Data Quality Notes & Limitations", h2_style))
            for w in insights["data_quality_warnings"]:
                story.append(Paragraph(f"• {_strip_md_bold(w)}", body_style))
                story.append(Spacer(1, 3))

        story.append(Paragraph("8. Conclusion", h2_style))
        story.append(Paragraph(
            f"This report synthesized {kpis['total_restaurants']:,} restaurant records across {kpis['total_cities']:,} "
            f"city markets. Recommendations focus on expanding digital delivery and reservation adoption, improving "
            f"consistency in lower-rated tiers, and leveraging high-satisfaction niche cuisines.",
            body_style,
        ))

        doc.build(story)
    buf.seek(0)
    return buf.getvalue()
