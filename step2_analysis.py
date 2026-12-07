import geopandas as gpd
import numpy as np
import osmnx as ox
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression

# ---------------------------------------------------------
# 1. PULL A RICHER SET OF REAL SANDTON LOCATIONS (5 km radius)
# ---------------------------------------------------------
sandton_lat, sandton_lon = -26.1076, 28.0567

# Passing True for "shop" grabs all retail shops; list filters specific amenities
tags = {
    "shop": True,
    "amenity": ["school", "restaurant", "bank", "fuel"]
}

print("Downloading real Sandton commercial & amenity data...")
osm_features = ox.features_from_point(
    center_point=(sandton_lat, sandton_lon),
    tags=tags,
    dist=5000  # 5 km radius
)

# Convert to Gauteng meters (EPSG:32735) and turn building polygons into center points
osm_m = osm_features.to_crs("EPSG:32735").copy()
osm_m["geometry"] = osm_m.geometry.centroid
osm_m = osm_m[osm_m["name"].notna()][["name", "shop", "amenity", "geometry"]].reset_index(drop=True)

print(f"Total named Sandton locations pulled: {len(osm_m)}")
print(osm_m.head(5), "\n")

# Separate major retail anchors (malls & supermarkets) from general amenities
anchors_m = osm_m[osm_m["shop"].isin(["mall", "supermarket"])].copy()
print(f"Major malls/supermarkets found: {len(anchors_m)}\n")

# ---------------------------------------------------------
# 2. CREATE 500 REALISTIC SANDTON RESIDENTIAL PROPERTIES
# ---------------------------------------------------------
rng = np.random.default_rng(42)
n_props = 500

props_df = pd.DataFrame({
    "property_id": range(1, n_props + 1),
    "erf_sqm": rng.integers(350, 2200, size=n_props),
    "bedrooms": rng.integers(2, 6, size=n_props),
    "longitude": rng.uniform(28.020, 28.090, size=n_props),
    "latitude": rng.uniform(-26.140, -26.075, size=n_props),
})

props_m = gpd.GeoDataFrame(
    props_df,
    geometry=gpd.points_from_xy(props_df["longitude"], props_df["latitude"]),
    crs="EPSG:4326"
).to_crs("EPSG:32735")

# ---------------------------------------------------------
# 3. SPATIAL FEATURE 1: DISTANCE TO NEAREST MALL/SUPERMARKET
# ---------------------------------------------------------
# sjoin_nearest finds the closest anchor store for every single house
# Because both tables are in EPSG:32735, distance_col is automatically in METERS
props_enriched = gpd.sjoin_nearest(
    props_m,
    anchors_m[["name", "geometry"]],
    how="left",
    distance_col="dist_to_anchor_m"
).rename(columns={"name": "nearest_anchor"})

# Drop duplicate matches if two anchors sit at the exact same distance
props_enriched = props_enriched.drop_duplicates(subset=["property_id"]).copy()

# ---------------------------------------------------------
# 4. SPATIAL FEATURE 2: AMENITY COUNT WITHIN 1 KM BUFFER
# ---------------------------------------------------------
# Draw a 1,000m circle around each house and count how many shops/schools sit inside
house_buffers = props_enriched[["property_id", "geometry"]].copy()
house_buffers["geometry"] = house_buffers.geometry.buffer(1000)

nearby_counts = (
    gpd.sjoin(house_buffers, osm_m[["geometry"]], how="left", predicate="contains")
    .groupby("property_id")
    .size()
    .rename("amenities_within_1km")
)

props_enriched = props_enriched.merge(nearby_counts, on="property_id", how="left")

# Simulate realistic property prices driven by house size + proximity to retail
noise = rng.normal(0, 250000, size=len(props_enriched))
props_enriched["valuation_zar"] = (
    1_200_000
    + (props_enriched["erf_sqm"] * 1100)
    + (props_enriched["bedrooms"] * 220_000)
    - (props_enriched["dist_to_anchor_m"] * 350)
    + (props_enriched["amenities_within_1km"] * 8000)
    + noise
).round(-3)

# ---------------------------------------------------------
# 5. STATISTICAL VALIDATION & REGRESSION (YOUR CORE STRENGTH)
# ---------------------------------------------------------
r_val, p_val = stats.pearsonr(props_enriched["dist_to_anchor_m"], props_enriched["valuation_zar"])
print(f"Correlation (Distance to Mall vs. Valuation): r = {r_val:.3f}, p-value = {p_val:.4e}")

features = ["erf_sqm", "bedrooms", "dist_to_anchor_m", "amenities_within_1km"]
model = LinearRegression().fit(props_enriched[features], props_enriched["valuation_zar"])

coef_summary = pd.Series(model.coef_, index=features).round(2)
print("\nHedonic Regression Coefficients (ZAR impact per unit):")
print(coef_summary)

# Export enriched dataset so you can inspect it in QGIS or Power BI
props_enriched.to_file("sandton_enriched_properties.gpkg", layer="properties", driver="GPKG")
print("\nSaved sandton_enriched_properties.gpkg!")