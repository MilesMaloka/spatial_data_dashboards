import geopandas as gpd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Sandton Property & Retail Catchment POC", layout="wide")

# ---------------------------------------------------------
# 1. LOAD ENRICHED SPATIAL DATA & CONVERT TO WGS84 FOR WEB MAPS
# ---------------------------------------------------------
@st.cache_data
def load_data():
    gdf = gpd.read_file("sandton_enriched_properties.gpkg", layer="properties")
    # Web map tiles (OpenStreetMap / Carto) require standard GPS degrees (EPSG:4326)
    gdf_wgs84 = gdf.to_crs("EPSG:4326")
    gdf_wgs84["lon"] = gdf_wgs84.geometry.x
    gdf_wgs84["lat"] = gdf_wgs84.geometry.y
    return gdf_wgs84.drop(columns=["geometry"])

df = load_data()

# ---------------------------------------------------------
# 2. SIDEBAR CONTROLS (CLIENT "WHAT-IF" FILTERS)
# ---------------------------------------------------------
st.sidebar.header("Catchment & Property Filters")

max_dist = st.sidebar.slider(
    "Max Distance to Nearest Mall/Supermarket (meters)",
    min_value=200,
    max_value=int(df["dist_to_anchor_m"].max()),
    value=1500,
    step=100
)

selected_beds = st.sidebar.multiselect(
    "Bedrooms",
    options=sorted(df["bedrooms"].unique()),
    default=sorted(df["bedrooms"].unique())
)

filtered = df[(df["dist_to_anchor_m"] <= max_dist) & (df["bedrooms"].isin(selected_beds))]

# ---------------------------------------------------------
# 3. HEADER & EXECUTIVE KPI METRICS
# ---------------------------------------------------------
st.title("Sandton Retail Catchment & Property Valuation POC")
st.caption("Interactive prototype evaluating residential property values by proximity to retail anchors.")

col1, col2, col3 = st.columns(3)
col1.metric("Properties in Catchment", f"{len(filtered):,}")
col2.metric("Median Valuation (ZAR)", f"R {filtered['valuation_zar'].median():,.0f}" if len(filtered) else "N/A")
col3.metric("Avg Distance to Retail", f"{filtered['dist_to_anchor_m'].mean():,.0f} m" if len(filtered) else "N/A")

st.divider()

# ---------------------------------------------------------
# 4. INTERACTIVE SPATIAL MAP & STATISTICAL TREND
# ---------------------------------------------------------
map_col, chart_col = st.columns([1.3, 1])

with map_col:
    st.subheader("Spatial Distribution of Properties")
    fig_map = px.scatter_map(
        filtered,
        lat="lat",
        lon="lon",
        color="valuation_zar",
        size="erf_sqm",
        hover_name="nearest_anchor",
        hover_data={
            "valuation_zar": ":,.0f",
            "dist_to_anchor_m": ":.0f",
            "amenities_within_1km": True,
            "lat": False,
            "lon": False,
        },
        color_continuous_scale="Teal",
        center={"lat": -26.1076, "lon": 28.0567},
        zoom=11.5,
        map_style="open-street-map",
        height=460,
    )
    fig_map.update_layout(margin={"r": 0, "t": 10, "l": 0, "b": 0})
    st.plotly_chart(fig_map, width="stretch")

with chart_col:
    st.subheader("Valuation vs. Distance to Retail Anchor")
    fig_scatter = px.scatter(
        filtered,
        x="dist_to_anchor_m",
        y="valuation_zar",
        color="bedrooms",
        labels={
            "dist_to_anchor_m": "Distance to Nearest Anchor (m)",
            "valuation_zar": "Estimated Valuation (ZAR)",
            "bedrooms": "Bedrooms",
        },
        height=460,
    )
    fig_scatter.update_layout(margin={"r": 10, "t": 10, "l": 10, "b": 10})
    st.plotly_chart(fig_scatter, width="stretch")