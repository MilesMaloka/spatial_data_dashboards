import geopandas as gpd
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Applicant Catchment Tracker",
    layout="wide",
)

# ---------------------------------------------------------
# 1. GENERATE TRAINING HUB & PHASE 2 APPLICANT LOCATIONS
# ---------------------------------------------------------
@st.cache_data
def load_applicants():
    rng = np.random.default_rng(2026)

    hubs = [
        ("Rosebank", -26.1458, 28.0413, 0.015, 18),
        ("Sandton", -26.1076, 28.0567, 0.025, 22),
        ("Alexandra", -26.1030, 28.0980, 0.015, 20),
        ("Randburg", -26.0936, 28.0064, 0.025, 18),
        ("Braamfontein / CBD", -26.1952, 28.0341, 0.020, 18),
        ("Midrand", -25.9992, 28.1263, 0.030, 16),
        ("Soweto", -26.2485, 27.8540, 0.035, 18),
        ("Tembisa", -25.9964, 28.2268, 0.025, 12),
        ("Roodepoort", -26.1625, 27.8725, 0.025, 10),
        ("Centurion", -25.8603, 28.1894, 0.030, 8),
    ]

    streams = ["Data Science", "Software Development", "IT Support & Cloud"]
    records = []
    idx = 1

    for suburb, lat_c, lon_c, spread, count in hubs:
        lats = rng.normal(lat_c, spread, size=count)
        lons = rng.normal(lon_c, spread, size=count)
        for lat, lon in zip(lats, lons):
            records.append({
                "applicant_id": f"APP-{idx:03d}",
                "applicant_name": f"Applicant {idx:03d}",
                "stream": rng.choice(streams),
                "suburb": suburb,
                "latitude": round(float(lat), 6),
                "longitude": round(float(lon), 6),
            })
            idx += 1

    return pd.DataFrame(records)


raw_df = load_applicants()

# ---------------------------------------------------------
# 2. SIDEBAR THEME SWITCHER & CATCHMENT CONTROLS
# ---------------------------------------------------------
st.sidebar.markdown(
    '<h2 style="margin-bottom:0.25rem;"><i class="bi bi-geo-alt-fill"></i> Geo-Screen Catchment</h2>',
    unsafe_allow_html=True,
)
theme_choice = st.sidebar.radio(
    "Dashboard Appearance",
    ["Executive Dark", "Modern Light"],
    index=0,
)

st.sidebar.divider()
st.sidebar.markdown(
    '<h4><i class="bi bi-sliders"></i> Phase 2 Catchment Filters</h4>',
    unsafe_allow_html=True,
)

radius_km = st.sidebar.slider(
    "Catchment Radius from Rosebank Hub (km)",
    min_value=2,
    max_value=35,
    value=10,
    step=1,
)

selected_streams = st.sidebar.multiselect(
    "Learnership Stream",
    options=sorted(raw_df["stream"].unique()),
    default=sorted(raw_df["stream"].unique()),
)

# ---------------------------------------------------------
# 3. LOAD BOOTSTRAP ICONS CDN & DYNAMIC THEME STYLES
# ---------------------------------------------------------
if theme_choice == "Executive Dark":
    bg_color = "#0B1120"
    card_bg = "#1E293B"
    border_color = "#334155"
    text_primary = "#F8FAFC"
    text_muted = "#94A3B8"
    accent_in = "#10B981"
    accent_fill = "rgba(16, 185, 129, 0.16)"
    accent_out = "#F43F5E"
    hq_color = "#38BDF8"
    plotly_template = "plotly_dark"
else:
    bg_color = "#F1F5F9"
    card_bg = "#FFFFFF"
    border_color = "#CBD5E1"
    text_primary = "#0F172A"
    text_muted = "#475569"
    accent_in = "#2563EB"
    accent_fill = "rgba(37, 99, 235, 0.14)"
    accent_out = "#F59E0B"
    hq_color = "#0F172A"
    plotly_template = "plotly_white"

st.markdown(
    f"""
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
    .stApp {{
        background-color: {bg_color};
        color: {text_primary};
    }}
    .banner-box {{
        background-color: {card_bg};
        border: 1px solid {border_color};
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 18px;
    }}
    .kpi-card {{
        background-color: {card_bg};
        border: 1px solid {border_color};
        border-left: 4px solid {accent_in};
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
    }}
    .kpi-label {{
        color: {text_muted};
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 6px;
    }}
    .kpi-label i {{
        color: {accent_in};
        font-size: 16px;
    }}
    .kpi-value {{
        color: {text_primary};
        font-size: 28px;
        font-weight: 700;
        line-height: 1.2;
    }}
    .section-heading {{
        color: {text_primary};
        font-size: 18px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 10px;
    }}
    .section-heading i {{
        color: {accent_in};
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 4. SPATIAL BUFFER & PHASE PROGRESSION ENGINE (EPSG:32735)
# ---------------------------------------------------------
filtered_df = raw_df[raw_df["stream"].isin(selected_streams)].copy()

hub_wgs84 = gpd.GeoDataFrame(
    {"hub": ["Rosebank Training Hub"]},
    geometry=gpd.points_from_xy([28.0413], [-26.1458]),
    crs="EPSG:4326",
)
hub_m = hub_wgs84.to_crs("EPSG:32735")

buffer_m = hub_m.copy()
buffer_m["geometry"] = buffer_m.geometry.buffer(radius_km * 1000)

applicants_m = gpd.GeoDataFrame(
    filtered_df,
    geometry=gpd.points_from_xy(filtered_df["longitude"], filtered_df["latitude"]),
    crs="EPSG:4326",
).to_crs("EPSG:32735")

hq_point_m = hub_m.geometry.iloc[0]
applicants_m["distance_km"] = (applicants_m.geometry.distance(hq_point_m) / 1000).round(2)

joined = gpd.sjoin(
    applicants_m,
    buffer_m[["hub", "geometry"]],
    how="left",
    predicate="within",
)

joined["phase_status"] = np.where(
    joined["hub"].notna(),
    "Phase 3: Shortlisted",
    "Phase 2 Hold",
)

buffer_wgs84 = buffer_m.to_crs("EPSG:4326")
ring_lon, ring_lat = buffer_wgs84.geometry.iloc[0].exterior.xy
shortlisted_df = joined[joined["hub"].notna()].sort_values("distance_km")

# ---------------------------------------------------------
# 5. HEADER BANNER & CDN-ICON KPI CARDS
# ---------------------------------------------------------
st.markdown(
    f"""
    <div class="banner-box">
        <h2 style="margin:0; color:{text_primary}; display:flex; align-items:center; gap:10px;">
            <i class="bi bi-radar" style="color:{accent_in};"></i>
            Learnership Applicant Catchment Command
        </h2>
        <p style="margin:6px 0 0 0; color:{text_muted}; font-size:15px;">
            Automated Phase 2 spatial screening — candidates within <b>{radius_km} km</b> of the Rosebank Training Hub advance to <b>Phase 3</b>.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

pass_rate = (len(shortlisted_df) / len(joined) * 100) if len(joined) else 0
avg_dist = shortlisted_df["distance_km"].mean() if len(shortlisted_df) else 0

k1, k2, k3, k4 = st.columns(4)

with k1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label"><i class="bi bi-people-fill"></i> Phase 2 Applicants</div>
            <div class="kpi-value">{len(joined):,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with k2:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label"><i class="bi bi-check-circle-fill"></i> Advance to Phase 3</div>
            <div class="kpi-value">{len(shortlisted_df):,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with k3:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label"><i class="bi bi-pie-chart-fill"></i> Catchment Pass Rate</div>
            <div class="kpi-value">{pass_rate:.1f}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with k4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label"><i class="bi bi-signpost-2-fill"></i> Avg Shortlisted Distance</div>
            <div class="kpi-value">{avg_dist:.1f} km</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.write("")

# ---------------------------------------------------------
# 6. MAP, SUBURB BREAKDOWN & ROSTER TABLE
# ---------------------------------------------------------
map_col, right_col = st.columns([1.3, 1])

with map_col:
    st.markdown(
        f'<div class="section-heading"><i class="bi bi-map-fill"></i> Catchment Map ({radius_km} km Radius)</div>',
        unsafe_allow_html=True,
    )

    fig = go.Figure()

    # Layer 1: Catchment ring
    fig.add_trace(
        go.Scattermap(
            lon=list(ring_lon),
            lat=list(ring_lat),
            mode="lines",
            fill="toself",
            fillcolor=accent_fill,
            line=dict(color=accent_in, width=2.5),
            name=f"{radius_km} km Zone",
            hoverinfo="skip",
        )
    )

    # Layer 2: Outside radius
    outside = joined[joined["hub"].isna()]
    fig.add_trace(
        go.Scattermap(
            lon=outside["longitude"],
            lat=outside["latitude"],
            mode="markers",
            marker=dict(size=9, color=accent_out, opacity=0.8),
            name="Phase 2 Hold",
            text=outside["applicant_id"] + " | " + outside["suburb"] + " (" + outside["distance_km"].astype(str) + " km)",
            hoverinfo="text",
        )
    )

    # Layer 3: Inside radius
    inside = joined[joined["hub"].notna()]
    fig.add_trace(
        go.Scattermap(
            lon=inside["longitude"],
            lat=inside["latitude"],
            mode="markers",
            marker=dict(size=10, color=accent_in, opacity=0.95),
            name="Phase 3: Shortlisted",
            text=inside["applicant_id"] + " | " + inside["suburb"] + " (" + inside["distance_km"].astype(str) + " km)",
            hoverinfo="text",
        )
    )

    # Layer 4: Rosebank Training Hub Pin
    fig.add_trace(
        go.Scattermap(
            lon=[28.0413],
            lat=[-26.1458],
            mode="markers",
            marker=dict(size=16, color=hq_color),
            name="Rosebank Training Hub",
            text=["Rosebank Training Hub"],
            hoverinfo="text",
        )
    )

    fig.update_layout(
        map=dict(
            style="open-street-map",
            center=dict(lat=-26.1458, lon=28.0413),
            zoom=9.6,
        ),
        margin=dict(r=0, t=10, l=0, b=0),
        height=520,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=text_primary),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0),
    )

    st.plotly_chart(fig, width="stretch")

with right_col:
    st.markdown(
        '<div class="section-heading"><i class="bi bi-bar-chart-fill"></i> Applicants by Suburb & Phase</div>',
        unsafe_allow_html=True,
    )
    suburb_summary = (
        joined.groupby(["suburb", "phase_status"])
        .size()
        .reset_index(name="count")
    )
    fig_bar = px.bar(
        suburb_summary,
        x="count",
        y="suburb",
        color="phase_status",
        orientation="h",
        barmode="stack",
        template=plotly_template,
        color_discrete_map={
            "Phase 3: Shortlisted": accent_in,
            "Phase 2 Hold": accent_out,
        },
        labels={"count": "Applicants", "suburb": "", "phase_status": "Status"},
        height=240,
    )
    fig_bar.update_layout(
        margin=dict(r=10, t=10, l=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    st.plotly_chart(fig_bar, width="stretch")

    st.markdown(
        '<div class="section-heading"><i class="bi bi-table"></i> Phase 3 Shortlisted Roster</div>',
        unsafe_allow_html=True,
    )
    display_cols = ["applicant_id", "suburb", "stream", "distance_km"]
    st.dataframe(
        shortlisted_df[display_cols],
        height=195,
        width="stretch",
        hide_index=True,
    )

    csv_export = shortlisted_df[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label=f"Export Phase 3 Candidates ({len(shortlisted_df)})",
        data=csv_export,
        file_name=f"phase3_shortlisted_within_{radius_km}km.csv",
        mime="text/csv",
        width="stretch",
    )