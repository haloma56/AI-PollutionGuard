from pathlib import Path
import sys
import pandas as pd  # type: ignore[import-untyped, reportMissingModuleSource]
import plotly.express as px  # type: ignore[import-untyped, reportMissingImports]
import streamlit as st  # type: ignore[reportMissingImports]

# ---------------------------------------------------------------------
# Project paths and imports
# ---------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
PROJECT_DIR = APP_DIR.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from app.charts import create_pollution_chart
from app.alerts import show_pollution_alert
from ai.predict import predict_pollution


st.set_page_config(
    page_title="AI-PollutionGuard | Air Quality",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# Professional dashboard theme
# ---------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        --ink: #172b2a;
        --muted: #71817e;
        --green: #087f5b;
        --green-dark: #075744;
        --mint: #eaf5f0;
        --line: #e3ece8;
        --surface: #ffffff;
        --canvas: #f5f8f7;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: var(--canvas);
        color: var(--ink);
    }

    [data-testid="stHeader"] {
        background: rgba(245, 248, 247, 0.92);
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #eaf5f0 0%, #f4f8f6 100%);
        border-right: 1px solid var(--line);
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 2rem;
    }

    .brand-kicker {
        color: var(--green);
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.13em;
        text-transform: uppercase;
        margin-bottom: 0.45rem;
    }

    .hero {
        background: linear-gradient(115deg, #073f35 0%, #087f5b 62%, #20a477 100%);
        border-radius: 22px;
        padding: 28px 32px;
        color: white;
        margin: 0.3rem 0 1.5rem 0;
        box-shadow: 0 12px 28px rgba(7, 87, 68, 0.14);
    }

    .hero h1 {
        color: white !important;
        font-size: 2.15rem !important;
        font-weight: 800 !important;
        margin: 0 0 0.35rem 0 !important;
        letter-spacing: -0.04em;
    }

    .hero p {
        color: rgba(255,255,255,0.83);
        margin: 0;
        font-size: 1rem;
    }

    .hero-tag {
        display: inline-block;
        margin-top: 1rem;
        padding: 6px 11px;
        border: 1px solid rgba(255,255,255,0.3);
        border-radius: 999px;
        color: white;
        font-size: 0.78rem;
        background: rgba(255,255,255,0.10);
    }

    h2, h3 {
        color: var(--ink) !important;
        font-weight: 750 !important;
        letter-spacing: -0.025em;
    }

    h2 {
        font-size: 1.45rem !important;
        margin-top: 0.4rem !important;
    }

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 17px 19px;
        box-shadow: 0 4px 14px rgba(20, 55, 45, 0.045);
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted);
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: var(--green-dark);
        font-size: 1.75rem;
        font-weight: 750;
    }

    [data-testid="stMetricDelta"] {
        font-size: 0.78rem;
    }

    div[data-testid="stPlotlyChart"],
    div[data-testid="stDataFrame"] {
        background: white;
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 8px;
        box-shadow: 0 4px 14px rgba(20, 55, 45, 0.035);
    }

    div[data-testid="stAlert"] {
        border-radius: 13px;
    }

    .section-note {
        color: var(--muted);
        font-size: 0.9rem;
        margin-top: -0.55rem;
        margin-bottom: 1rem;
    }

    .status-pill {
        display: inline-block;
        border-radius: 999px;
        padding: 6px 12px;
        font-size: 0.78rem;
        font-weight: 700;
        background: #eaf5f0;
        color: #087f5b;
    }

    .footer {
        color: #8a9995;
        font-size: 0.78rem;
        text-align: center;
        padding: 1.5rem 0 0.5rem 0;
    }

    hr {
        border-color: var(--line) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------
# Data and city coordinates
# The dataset currently contains four cities. The map displays cities
# that actually exist in the CSV; it does not invent readings for others.
# ---------------------------------------------------------------------
DATA_FILE = PROJECT_DIR / "data" / "pollution.csv"


# ---------------------------------------------------------------------
# All 69 Algerian wilaya capitals
# Coordinates are retrieved and cached automatically.
# ---------------------------------------------------------------------

WILAYA_CAPITALS = [
    "Adrar", "Chlef", "Laghouat", "Oum El Bouaghi",
    "Batna", "Bejaia", "Biskra", "Bechar",
    "Blida", "Bouira", "Tamanrasset", "Tebessa",
    "Tlemcen", "Tiaret", "Tizi Ouzou", "Alger",
    "Djelfa", "Jijel", "Setif", "Saida",
    "Skikda", "Sidi Bel Abbes", "Annaba", "Guelma",
    "Constantine", "Medea", "Mostaganem", "M'Sila",
    "Mascara", "Ouargla", "Oran", "El Bayadh",
    "Illizi", "Bordj Bou Arreridj", "Boumerdes",
    "El Tarf", "Tindouf", "Tissemsilt", "El Oued",
    "Khenchela", "Souk Ahras", "Tipaza", "Mila",
    "Ain Defla", "Naama", "Ain Temouchent",
    "Ghardaia", "Relizane",
    "Timimoun", "Bordj Badji Mokhtar",
    "Ouled Djellal", "Beni Abbes", "In Salah",
    "In Guezzam", "Touggourt", "Djanet",
    "El M'Ghair", "El Meniaa",
    "Aflou", "Barika", "El Kantara", "Bir El Ater",
    "El Aricha", "Ksar Chellala", "Ain Oussara",
    "Messaad", "Ksar El Boukhari", "Bou Saada",
    "El Abiodh Sidi Cheikh"
]


@st.cache_data(show_spinner="Loading Algerian city locations...")
def get_wilaya_coordinates(names):

    from geopy.geocoders import Nominatim
    import time

    geolocator = Nominatim(
        user_agent="AI_PollutionGuard_Dashboard"
    )

    coordinates = {}

    for name in names:
        try:
            location = geolocator.geocode(
                f"{name}, Algeria",
                timeout=15
            )

            if location:
                coordinates[name] = (
                    location.latitude,
                    location.longitude
                )

        except Exception:
            pass

        # Respect the geocoding service request limit
        time.sleep(1.1)

    return coordinates


CITY_COORDINATES = get_wilaya_coordinates(
    WILAYA_CAPITALS
)


def load_data():
    frame = pd.read_csv(DATA_FILE)
    required = {
        "City", "Date", "PM2.5", "PM10", "CO", "Temperature", "Humidity"
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing columns in pollution.csv: {', '.join(sorted(missing))}")

    frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
    for col in ["PM2.5", "PM10", "CO", "Temperature", "Humidity"]:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    frame = frame.dropna(subset=["City", "Date", "PM2.5", "PM10", "CO"])
    return frame


@st.cache_data
def cached_data():
    return load_data()


try:
    data = cached_data()
except Exception as error:
    st.error(f"Could not load the dataset: {error}")
    st.stop()

if data.empty:
    st.warning("The dataset does not contain usable measurements.")
    st.stop()

# Simple PM2.5 categories for this educational dashboard.
# These are indicative display bands, not an official Algerian AQI.
def pollution_level(pm25):
    if pm25 <= 12:
        return "Good", "#16a36a"
    if pm25 <= 35.4:
        return "Moderate", "#e5a000"
    if pm25 <= 55.4:
        return "High", "#e87535"
    return "Very high", "#d94b4b"


# ---------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------

cities = sorted(
    set(data["City"].dropna().unique())
    | set(WILAYA_CAPITALS)
)

default_city = "Alger" if "Alger" in cities else cities[0]

if "selected_city" not in st.session_state:
    st.session_state.selected_city = default_city

st.sidebar.markdown("## 🌍 Control Panel")

st.sidebar.selectbox(
    "Select Wilaya",
    options=cities,
    key="selected_city"
)

st.sidebar.divider()

st.sidebar.markdown("### Pollution Legend")
st.sidebar.markdown("🟢 Good")
st.sidebar.markdown("🟡 Moderate")
st.sidebar.markdown("🟠 High")
st.sidebar.markdown("🔴 Very High")

# Define selected city AFTER selectbox
selected_city = st.session_state.selected_city

# Latest measurement for every city in the CSV
available_latest = (
    data.sort_values("Date")
    .groupby("City", as_index=False)
    .tail(1)
    .copy()
)

# Build map locations
city_locations = pd.DataFrame([
    {
        "City": name,
        "Latitude": coords[0],
        "Longitude": coords[1]
    }
    for name, coords in CITY_COORDINATES.items()
])

# Merge locations with actual measurements
latest_by_city = city_locations.merge(
    available_latest,
    on="City",
    how="left"
)

def get_map_level(value):
    if pd.isna(value):
        return "No data"

    return pollution_level(float(value))[0]

latest_by_city["Level"] = (
    latest_by_city["PM2.5"].apply(get_map_level)
)

latest_by_city["MarkerSize"] = latest_by_city["PM2.5"].apply(
    lambda value: (
        max(9, min(25, float(value) / 2))
        if pd.notna(value) else 9
    )
)

# Include all mapped wilayas in the sidebar
cities = sorted(
    set(data["City"].dropna().unique())
    | set(WILAYA_CAPITALS)
)



# ---------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <div class="brand-kicker" style="color:#b9f0d8">Environmental intelligence</div>
        <h1>🌍 AI-PollutionGuard</h1>
        <p>Air quality monitoring and machine-learning insights for Algerian cities.</p>
        <span class="hero-tag">● Dashboard overview</span>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# INTERACTIVE ALGERIA MAP
# ---------------------------------------------------------------------

st.markdown("## 🗺️ Algeria Pollution Map")

st.caption(
    "Click on any city marker to update the entire dashboard."
)

map_fig = px.scatter_map(
    latest_by_city,
    lat="Latitude",
    lon="Longitude",
    color="Level",

    color_discrete_map={
        "Good": "#16a36a",
        "Moderate": "#e5a000",
        "High": "#e87535",
        "Very high": "#d94b4b",
        "No data": "#9ca3af"
    },

    size="MarkerSize",
    size_max=24,

    hover_name="City",

    hover_data={
        "PM2.5": ":.1f",
        "PM10": ":.1f",
        "CO": ":.2f",
        "Temperature": ":.1f",
        "Humidity": ":.1f",
        "Level": True,
        "Latitude": False,
        "Longitude": False,
        "MarkerSize": False
    },

    custom_data=["City"],

    zoom=4.1,
    center={"lat": 35.2, "lon": 2.8},

    height=570,
    map_style="open-street-map"
)

map_fig.update_layout(
    margin=dict(l=0, r=0, t=10, b=0),
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(
        family="DM Sans",
        color="#243b36"
    ),
    legend_title_text="Pollution level"
)

map_event = st.plotly_chart(
    map_fig,
    use_container_width=True,
    key="algeria_pollution_map",
    on_select="rerun",
    selection_mode="points"
)

# Detect clicked city
if map_event and map_event.selection.points:

    point = map_event.selection.points[0]

    custom_data = point.get("customdata")

    if custom_data is not None:

        clicked_city = (
            custom_data[0]
            if isinstance(custom_data, (list, tuple))
            else custom_data
        )

        if (
            clicked_city in cities
            and clicked_city != st.session_state.selected_city
        ):
            st.session_state.selected_city = clicked_city
            st.rerun()

st.caption(
    f"Locations displayed: {len(latest_by_city)}"
    f" | Cities with data: {latest_by_city['PM2.5'].notna().sum()}"
)

st.divider()


# ---------------------------------------------------------------------
# SELECTED CITY DASHBOARD
# ---------------------------------------------------------------------

selected_city = st.session_state.selected_city

city_data = (
    data[data["City"] == selected_city]
    .copy()
    .sort_values("Date")
)

st.markdown("## 📍 City Details")
st.markdown(f"### {selected_city}")

if city_data.empty:

    st.warning(
        f"No pollution measurements available for {selected_city}."
    )

    st.info(
        "This wilaya is displayed on the map, "
        "but its measurements have not been added to pollution.csv yet."
    )

else:

    latest = city_data.iloc[-1]

    pm25 = float(latest.loc["PM2.5"])
    pm10 = float(latest["PM10"])
    co = float(latest["CO"])
    temperature = float(latest["Temperature"])
    humidity = float(latest["Humidity"])

    level, level_color = pollution_level(pm25)

    st.caption(
        f"Last measurement: {latest['Date']:%d %B %Y}"
    )

    st.markdown(
        f"""
        <div style="
            background:white;
            border:1px solid #e3ece8;
            border-left:5px solid {level_color};
            padding:15px 20px;
            border-radius:12px;
            margin-bottom:20px;
        ">
            <b>Air quality:</b>
            <span style="color:{level_color};font-weight:800">
                {level}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("PM2.5", f"{pm25:.1f} µg/m³")
    c2.metric("PM10", f"{pm10:.1f} µg/m³")
    c3.metric("CO", f"{co:.2f} mg/m³")

    c4, c5 = st.columns(2)

    c4.metric("Temperature", f"{temperature:.1f} °C")
    c5.metric("Humidity", f"{humidity:.1f} %")

    st.divider()

    # AI prediction
    st.markdown("## 🤖 AI Pollution Prediction")

    try:
        predicted_co = predict_pollution(
            pm25,
            pm10,
            temperature,
            humidity
        )

        st.metric(
            "Predicted CO",
            f"{float(predicted_co):.3f} mg/m³"
        )

    except Exception as error:
        st.warning(f"Prediction unavailable: {error}")

    st.divider()

    # Historical chart
    st.markdown("## 📈 Pollution History")

    trend_fig = create_pollution_chart(city_data)

    st.plotly_chart(
        trend_fig,
        use_container_width=True
    )

    st.markdown("## Measurement History")

    st.dataframe(
        city_data.sort_values("Date", ascending=False),
        use_container_width=True,
        hide_index=True
    )


# ---------------------------------------------------------------------
# CITY SUMMARY
# ---------------------------------------------------------------------

st.markdown("## 📊 Wilaya Pollution Overview")

summary_cols = st.columns(4)

for index, (_, row) in enumerate(latest_by_city.iterrows()):

    with summary_cols[index % 4]:

        if pd.isna(row["PM2.5"]):

            st.metric(
                str(row["City"]),
                "No data"
            )

        else:

            city_level, city_color = pollution_level(
                float(row["PM2.5"])
            )

            st.metric(
                str(row["City"]),
                f"{float(row['PM2.5']):.1f} µg/m³",
                delta=city_level
            )

