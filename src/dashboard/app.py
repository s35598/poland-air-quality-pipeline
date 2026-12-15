"""Poland Air Quality Dashboard - Streamlit Application."""

import sys
from pathlib import Path

import duckdb
import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils import get_settings

st.set_page_config(
    page_title="Poland Air Quality Dashboard",
    page_icon="🌬️",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_db_connection():
    """Get cached DuckDB connection."""
    settings = get_settings()
    db_path = settings.duckdb_path
    if not db_path.exists():
        st.error(f"Database not found at {db_path}. Run the pipeline first.")
        st.stop()
    return duckdb.connect(str(db_path), read_only=True)


@st.cache_data(ttl=300)
def load_daily_data() -> pd.DataFrame:
    """Load daily air quality data."""
    conn = get_db_connection()
    try:
        return conn.execute(
            "SELECT * FROM marts.mart_daily_air_quality ORDER BY measurement_date"
        ).df()
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_exceedances() -> pd.DataFrame:
    """Load WHO exceedance data."""
    conn = get_db_connection()
    try:
        return conn.execute(
            "SELECT * FROM marts.mart_who_exceedances ORDER BY measurement_date"
        ).df()
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_station_ranking() -> pd.DataFrame:
    """Load station ranking data."""
    conn = get_db_connection()
    try:
        return conn.execute("SELECT * FROM marts.mart_station_ranking ORDER BY overall_rank").df()
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_weather_correlation() -> pd.DataFrame:
    """Load weather correlation data."""
    conn = get_db_connection()
    try:
        return conn.execute(
            "SELECT * FROM marts.mart_pollution_weather_correlation ORDER BY measurement_date"
        ).df()
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_stations() -> pd.DataFrame:
    """Load station locations."""
    conn = get_db_connection()
    try:
        return conn.execute("SELECT * FROM staging.stg_gios_stations").df()
    except Exception:
        return pd.DataFrame()


def main():
    st.title("🌬️ Poland Air Quality Dashboard")
    st.markdown("**Real-time air quality monitoring across Polish cities**")

    daily_df = load_daily_data()
    exceedances_df = load_exceedances()
    ranking_df = load_station_ranking()
    weather_df = load_weather_correlation()
    stations_df = load_stations()

    if daily_df.empty:
        st.warning("No data available. Please run the pipeline first: `make run`")
        st.code("make extract && make transform", language="bash")
        return

    with st.sidebar:
        st.header("🔧 Filters")

        cities = sorted(daily_df["city"].dropna().unique().tolist())
        selected_cities = st.multiselect(
            "Select Cities",
            cities,
            default=["Warsaw"] if "Warsaw" in cities else cities[:3],
        )

        if daily_df["measurement_date"].dtype == "object":
            daily_df["measurement_date"] = pd.to_datetime(daily_df["measurement_date"])

        date_range = st.date_input(
            "Date Range",
            value=(
                daily_df["measurement_date"].min(),
                daily_df["measurement_date"].max(),
            ),
            min_value=daily_df["measurement_date"].min(),
            max_value=daily_df["measurement_date"].max(),
        )

        pollutant = st.selectbox(
            "Primary Pollutant",
            ["PM2.5", "PM10", "NO2", "O3", "SO2"],
            index=0,
        )

    pollutant_col_map = {
        "PM2.5": "pm25_avg",
        "PM10": "pm10_avg",
        "NO2": "no2_avg",
        "O3": "o3_avg",
        "SO2": "so2_avg",
    }
    pollutant_col = pollutant_col_map.get(pollutant, "pm25_avg")

    filtered_df = daily_df[daily_df["city"].isin(selected_cities)] if selected_cities else daily_df

    if len(date_range) == 2:
        start_date, end_date = date_range
        filtered_df = filtered_df[
            (filtered_df["measurement_date"] >= pd.Timestamp(start_date))
            & (filtered_df["measurement_date"] <= pd.Timestamp(end_date))
        ]

    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "📈 Time Series", "🗺️ Map", "🏆 Rankings"])

    with tab1:
        st.header("Air Quality Overview")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            avg_pm25 = filtered_df["pm25_avg"].mean()
            st.metric(
                "Avg PM2.5",
                f"{avg_pm25:.1f} µg/m³" if pd.notna(avg_pm25) else "N/A",
                delta=None,
                help="WHO guideline: 15 µg/m³",
            )

        with col2:
            avg_pm10 = filtered_df["pm10_avg"].mean()
            st.metric(
                "Avg PM10",
                f"{avg_pm10:.1f} µg/m³" if pd.notna(avg_pm10) else "N/A",
                help="WHO guideline: 45 µg/m³",
            )

        with col3:
            if not exceedances_df.empty:
                total_exceedances = exceedances_df["total_exceedances"].sum()
                st.metric("WHO Exceedances", f"{total_exceedances:,} days")
            else:
                st.metric("WHO Exceedances", "N/A")

        with col4:
            days_with_data = len(filtered_df["measurement_date"].unique())
            st.metric("Days Monitored", f"{days_with_data:,}")

        st.subheader(f"{pollutant} Distribution by City")
        if pollutant_col in filtered_df.columns:
            fig = px.box(
                filtered_df,
                x="city",
                y=pollutant_col,
                color="city",
                title=f"{pollutant} Distribution",
            )
            fig.add_hline(
                y=15 if pollutant == "PM2.5" else 45 if pollutant == "PM10" else 25,
                line_dash="dash",
                line_color="red",
                annotation_text="WHO Guideline",
            )
            st.plotly_chart(fig, use_container_width=True)

        if not exceedances_df.empty and selected_cities:
            st.subheader("WHO Guideline Exceedance Heatmap")
            exc_filtered = exceedances_df[exceedances_df["city"].isin(selected_cities)]
            if not exc_filtered.empty:
                pivot = exc_filtered.pivot_table(
                    values="total_exceedances",
                    index="city",
                    columns=exc_filtered["measurement_date"].dt.strftime("%Y-%m-%d"),
                    aggfunc="sum",
                    fill_value=0,
                )
                fig = px.imshow(
                    pivot,
                    aspect="auto",
                    color_continuous_scale="RdYlGn_r",
                    title="Daily Exceedances (Red = More Pollutants Over WHO Limits)",
                )
                st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.header("Time Series Analysis")

        if pollutant_col in filtered_df.columns:
            fig = px.line(
                filtered_df,
                x="measurement_date",
                y=pollutant_col,
                color="city",
                title=f"{pollutant} Over Time",
                labels={pollutant_col: f"{pollutant} (µg/m³)"},
            )
            who_limit = {"PM2.5": 15, "PM10": 45, "NO2": 25, "O3": 100, "SO2": 40}
            if pollutant in who_limit:
                fig.add_hline(
                    y=who_limit[pollutant],
                    line_dash="dash",
                    line_color="red",
                    annotation_text=f"WHO Limit ({who_limit[pollutant]})",
                )
            st.plotly_chart(fig, use_container_width=True)

        if not weather_df.empty and selected_cities:
            st.subheader("Pollution vs Weather Correlation")
            weather_filtered = weather_df[weather_df["city"].isin(selected_cities)]
            if not weather_filtered.empty and "pm25_avg" in weather_filtered.columns:
                fig = px.scatter(
                    weather_filtered,
                    x="temp_avg",
                    y="pm25_avg",
                    color="city",
                    size="wind_avg",
                    hover_data=["measurement_date", "humidity_avg"],
                    title="PM2.5 vs Temperature (bubble size = wind speed)",
                    labels={
                        "temp_avg": "Temperature (°C)",
                        "pm25_avg": "PM2.5 (µg/m³)",
                    },
                )
                st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.header("Station Map")

        if not stations_df.empty:
            center_lat = stations_df["latitude"].mean()
            center_lon = stations_df["longitude"].mean()
            m = folium.Map(location=[center_lat, center_lon], zoom_start=6)

            for _, row in stations_df.iterrows():
                if pd.notna(row["latitude"]) and pd.notna(row["longitude"]):
                    folium.CircleMarker(
                        location=[row["latitude"], row["longitude"]],
                        radius=8,
                        popup=f"{row['station_name']}<br>{row.get('city_name', 'Unknown')}",
                        color="blue",
                        fill=True,
                        fillOpacity=0.7,
                    ).add_to(m)

            st_folium(m, width=800, height=500)
        else:
            st.info("No station location data available.")

    with tab4:
        st.header("City Rankings")

        if not ranking_df.empty:
            st.subheader("🏆 Air Quality Leaderboard")

            display_cols = [
                "city",
                "overall_rank",
                "air_quality_grade",
                "pm25_overall_avg",
                "pm10_overall_avg",
                "pm25_exceedance_pct",
                "days_with_data",
            ]
            display_cols = [c for c in display_cols if c in ranking_df.columns]
            st.dataframe(
                ranking_df[display_cols].style.format(
                    {
                        "pm25_overall_avg": "{:.1f}",
                        "pm10_overall_avg": "{:.1f}",
                        "pm25_exceedance_pct": "{:.1f}%",
                    },
                    na_rep="N/A",
                ),
                use_container_width=True,
            )

            if "pm25_overall_avg" in ranking_df.columns:
                fig = px.bar(
                    ranking_df.sort_values("pm25_overall_avg"),
                    x="city",
                    y="pm25_overall_avg",
                    color="air_quality_grade"
                    if "air_quality_grade" in ranking_df.columns
                    else None,
                    title="Average PM2.5 by City",
                )
                fig.add_hline(y=15, line_dash="dash", line_color="red")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No ranking data available.")

    st.markdown("---")
    st.markdown(
        """
        **Data Sources**: GIOŚ (Polish Chief Inspectorate of Environmental Protection), Open-Meteo
        **WHO Guidelines**: PM2.5 < 15 µg/m³, PM10 < 45 µg/m³, NO2 < 25 µg/m³
        Built with ❤️ using DuckDB, dbt, and Streamlit
        """
    )


if __name__ == "__main__":
    main()
