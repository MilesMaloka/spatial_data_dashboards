import geopandas as gpd
import osmnx as ox
from shapely.geometry import Point

# 1. Sandton central coordinate (latitude, longitude)
sandton_lat, sandton_lon = -26.1076, 28.0567

# 2. Pull real malls and supermarkets within 3,000 meters (3 km) of Sandton
tags = {"shop": ["mall", "supermarket"]}
sandton_shops = ox.features_from_point(
    center_point=(sandton_lat, sandton_lon),
    tags=tags,
    dist=3000
)

# 3. Convert to meters (UTM Zone 35S) and convert building polygons to center points
sandton_shops = sandton_shops.to_crs("EPSG:32735")
sandton_shops["geometry"] = sandton_shops.geometry.centroid

# Filter out rows without a shop name and print the first 10
named_shops = sandton_shops[["name", "shop", "geometry"]].dropna(subset=["name"])
print(named_shops.head(10))

# 4. Create a 3 km buffer polygon around Sandton center so you have a boundary layer too
sandton_center = gpd.GeoDataFrame(
    {"area_name": ["Sandton 3km Catchment"]},
    geometry=[Point(sandton_lon, sandton_lat)],
    crs="EPSG:4326"
).to_crs("EPSG:32735")
sandton_center["geometry"] = sandton_center.geometry.buffer(3000)

# 5. Save both layers to a GeoPackage file
sandton_center.to_file("sandton_data.gpkg", layer="catchment_boundary", driver="GPKG")
named_shops.to_file("sandton_data.gpkg", layer="shops", driver="GPKG")
print("\nSaved sandton_data.gpkg successfully!")