"""Module 4: Geographic Intelligence."""

from __future__ import annotations

import folium
from folium.plugins import MarkerCluster
import pandas as pd
import pydeck as pdk
import streamlit as st
from streamlit_folium import st_folium

from utils.analytics import get_city_summary
from utils.ui_components import render_top_navbar


df = st.session_state["cleaned_df"]
render_top_navbar("Geographic Intelligence", filtered_count=len(df))

if "latitude" not in df.columns or "longitude" not in df.columns:
    st.warning("This dataset does not contain Latitude / Longitude columns required for Geographic Intelligence.")
    st.stop()

valid_geo = df[df["has_valid_coords"]].copy() if "has_valid_coords" in df.columns else df.dropna(subset=["latitude", "longitude"])
invalid_count = len(df) - len(valid_geo)

m1, m2, m3 = st.columns(3)
with m1:
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Mappable Restaurants</div>'
        f'<div class="ds-kpi-value">{len(valid_geo):,}</div>'
        f'<div class="ds-kpi-sub">Valid lat/lon coordinates</div></div>',
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Invalid / Missing Coords</div>'
        f'<div class="ds-kpi-value">{invalid_count:,}</div>'
        f'<div class="ds-kpi-sub">Safely excluded from map</div></div>',
        unsafe_allow_html=True,
    )
with m3:
    cities_mapped = int(valid_geo["city"].nunique()) if "city" in valid_geo.columns else 0
    st.markdown(
        f'<div class="ds-kpi"><div class="ds-kpi-label">Cities Mapped</div>'
        f'<div class="ds-kpi-value">{cities_mapped:,}</div>'
        f'<div class="ds-kpi-sub">Distinct geographic hubs</div></div>',
        unsafe_allow_html=True,
    )

if valid_geo.empty:
    st.error("No valid geographic coordinates remain after validation.")
    st.stop()

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

f1, f2, f3 = st.columns([1.2, 1, 1])
with f1:
    cities = ["All Cities"] + sorted(valid_geo["city"].dropna().unique().tolist()) if "city" in valid_geo.columns else ["All Cities"]
    sel_city = st.selectbox("Focus City", cities)
with f2:
    map_mode = st.selectbox("Map Engine", ["Folium Cluster Map", "PyDeck Density Hexagon Map"])
with f3:
    min_rating = st.slider("Minimum Rating Filter", 0.0, 5.0, 0.0, 0.1)

geo_filtered = valid_geo.copy()
if sel_city != "All Cities" and "city" in geo_filtered.columns:
    geo_filtered = geo_filtered[geo_filtered["city"] == sel_city]
if min_rating > 0 and "aggregate_rating" in geo_filtered.columns:
    geo_filtered = geo_filtered[geo_filtered["aggregate_rating"].fillna(0) >= min_rating]

if geo_filtered.empty:
    st.info("No mappable restaurants match the selected location filter.")
    st.stop()

center_lat = float(geo_filtered["latitude"].median())
center_lon = float(geo_filtered["longitude"].median())
zoom = 11 if sel_city != "All Cities" else 3

if map_mode == "Folium Cluster Map":
    sample_geo = geo_filtered.head(1500)
    if len(geo_filtered) > 1500:
        st.caption(f"Rendering first 1,500 markers out of {len(geo_filtered):,} for smooth browser performance.")
    fmap = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles="CartoDB dark_matter")
    cluster = MarkerCluster().add_to(fmap)

    for _, row in sample_geo.iterrows():
        rating = row.get("aggregate_rating", None)
        r_str = f"{rating:.1f}" if pd.notna(rating) and rating > 0 else "Unrated"
        popup_html = (
            f"<b>{row.get('restaurant_name', 'Restaurant')}</b><br>"
            f"City: {row.get('city', 'N/A')}<br>"
            f"Cuisines: {row.get('cuisines', 'N/A')}<br>"
            f"Rating: {r_str} | Votes: {int(row.get('votes', 0))}"
        )
        color = "green" if (pd.notna(rating) and rating >= 4.0) else ("orange" if (pd.notna(rating) and rating >= 3.0) else "red")
        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=6,
            color=color,
            fill=True,
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=260),
        ).add_to(cluster)

    st_folium(fmap, width=None, height=520, returned_objects=[])
else:
    deck_df = geo_filtered[["latitude", "longitude", "restaurant_name", "city", "aggregate_rating"]].copy()
    deck_df["rating_display"] = deck_df["aggregate_rating"].fillna(0).round(1)
    hex_layer = pdk.Layer(
        "HexagonLayer",
        data=deck_df,
        get_position=["longitude", "latitude"],
        radius=4500 if sel_city == "All Cities" else 600,
        elevation_scale=120 if sel_city == "All Cities" else 35,
        elevation_range=[0, 1500],
        pickable=True,
        extruded=True,
    )
    scatter_layer = pdk.Layer(
        "ScatterplotLayer",
        data=deck_df,
        get_position=["longitude", "latitude"],
        get_color="[6, 182, 212, 180]",
        get_radius=1200 if sel_city == "All Cities" else 180,
        pickable=True,
    )
    st.pydeck_chart(
        pdk.Deck(
            map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
            initial_view_state=pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=zoom, pitch=38),
            layers=[hex_layer, scatter_layer],
            tooltip={"text": "{restaurant_name}\nCity: {city}\nRating: {rating_display}"},
        ),
        use_container_width=True,
    )

st.markdown("### City-wise Geographic Concentration")
city_geo = get_city_summary(geo_filtered)
if not city_geo.empty:
    st.dataframe(city_geo, use_container_width=True, height=320)
