# Spatial Analytics & Geospatial Decision Dashboards

An end-to-end portfolio of interactive geospatial analytics and predictive modeling applications built with **Python**, **GeoPandas**, **Scikit-learn**, **Plotly**, and **Streamlit**. Both projects demonstrate metric coordinate reprojection (`EPSG:32735`), spatial joins, buffer analysis, and interactive web deployment.

---

## Live Interactive Demos

* **Sandton Property Valuation & Retail Catchment POC:** [Link](https://propertyvalueestimator.streamlit.app/)
* **Learnership Applicant Catchment Tracker:** [Link](https://spatialdatadashboardsgit-nnhgktlwitvjtnzaq8kw44.streamlit.app/)

---

## Projects Overview

### 1. Sandton Property Valuation & Retail Catchment POC
**Scripts:** `step2_analysis.py` (ETL & regression pipeline) | `dashboard_poc.py` (Streamlit app)

Quantifies how proximity to major shopping centers and local amenities influences residential property valuations across Sandton, Johannesburg.

* **Real-World Spatial Extraction:** Pulls named retail anchors and local amenities (malls, supermarkets, schools, restaurants, banks, and fuel stations) within 5 km of Sandton Central from OpenStreetMap via `osmnx`.
* **Metric Standardization (`EPSG:32735`):** Reprojects geometries from GPS degrees (`EPSG:4326`) to Gauteng meters (`EPSG:32735`) and collapses building footprint polygons into uniform center pins using `.centroid`.
* **Spatial Feature Engineering:** Computes exact distance to the closest retail anchor (`gpd.sjoin_nearest`) and counts neighborhood amenities within a 1,000-meter radius (`.buffer(1000)` + `gpd.sjoin`).
* **Hedonic Valuation Modeling:** Validates spatial price gradients ($r = -0.304$) and trains a `scikit-learn` `LinearRegression` model to separate location premiums from stand size (`erf_sqm`) and bedroom count, exporting the enriched dataset to `sandton_enriched_properties.gpkg`.
* **Interactive Catchment Explorer:** Links a spatial bubble map (encoding valuation by color depth and land area by circle size) with a valuation-vs-distance scatter plot controlled by sidebar catchment and bedroom filters.

---

### 2. Learnership Applicant Catchment Tracker
**Script:** `applicant_catchment.py`

Replaces manual suburb-by-suburb spreadsheet checks with automated point-in-polygon geographic screening to shortlist candidates living within an adjustable commuter radius of a central Rosebank training hub.

* **Dynamic Metric Buffering (`EPSG:32735`):** Projects applicant and training-hub coordinates into Gauteng meters and generates a live circular catchment zone (`.buffer(radius_km * 1000)`) controlled by a 2–35 km sidebar slider.
* **Automated Phase Progression:** Executes a `within` spatial join (`gpd.sjoin(..., predicate="within")`) to classify applicants inside the buffer into **Phase 3: Shortlisted** and candidates outside into **Phase 2 Hold**.
* **Decision-Support Interface:** Features KPI summary cards, a color-coded catchment map, a stacked suburb-by-phase breakdown chart, an **Executive Dark / Modern Light** theme switcher, and one-click CSV roster exports.

---

## Repository Structure

```text
├── step2_analysis.py                  # OSM data extraction, spatial joins & hedonic regression
├── sandton_enriched_properties.gpkg   # Enriched GeoPackage consumed by dashboard_poc.py
├── dashboard_poc.py                   # Interactive Sandton property valuation dashboard
├── applicant_catchment.py             # Interactive learnership catchment screening app
├── requirements.txt                   # Cloud deployment dependencies
└── README.md
