# 🌬️ Poland Air Quality Pipeline

**An end-to-end ELT data pipeline for Polish air quality monitoring**

[![CI Pipeline](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![dbt](https://img.shields.io/badge/dbt-1.8+-orange.svg)](https://www.getdbt.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A portfolio-quality data engineering project that extracts air quality and weather data from Polish monitoring stations, transforms it using modern analytics engineering practices, and visualizes insights about pollution levels across Polish cities.

## 🎯 Key Features

- **Real-time data extraction** from GIOŚ (Polish Environmental Protection Agency) and Open-Meteo APIs
- **Incremental loading** with retry logic and exponential backoff
- **Modern data warehouse** using DuckDB (no server required!)
- **dbt transformations** with staging, intermediate, and mart layers
- **29 automated data quality tests** covering uniqueness, nullability, and value ranges
- **Interactive Streamlit dashboard** with maps, charts, and city comparisons
- **WHO guideline tracking** to identify pollution exceedance days
- **Scheduled daily runs** via GitHub Actions

## 📊 Sample Insights

From the sample data analysis, the pipeline reveals:

| City | PM2.5 (µg/m³) | PM10 (µg/m³) | Air Quality Grade |
|------|---------------|--------------|-------------------|
| Wrocław | 12.5 | 23.5 | ⭐ Excellent |
| Warsaw | 17.2 | 31.1 | ✅ Good |
| Kraków | 39.0 | 53.5 | ⚠️ Poor |

**Key findings:**
- **Kraków** shows "high inversion risk" due to cold temperatures (-2.85°C) and low wind speeds (4.75 km/h), trapping pollutants
- **Wrocław** benefits from stronger winds (avg 15 km/h), dispersing pollution effectively
- **Warsaw** exceeds WHO PM2.5 guidelines (15 µg/m³) on most winter days
- Temperature inversions and low wind correlate strongly with elevated PM2.5

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Sources
        A[GIOŚ API] 
        B[Open-Meteo API]
    end
    
    subgraph Extract
        C[Python Extractors]
    end
    
    subgraph Raw Layer
        D[(JSON/Parquet)]
    end
    
    subgraph Staging
        E[stg_gios_stations]
        F[stg_gios_measurements]
        G[stg_open_meteo_*]
    end
    
    subgraph Intermediate
        H[int_hourly_air_quality]
        I[int_air_quality_weather]
    end
    
    subgraph Marts
        J[mart_daily_air_quality]
        K[mart_who_exceedances]
        L[mart_station_ranking]
        M[mart_pollution_weather_correlation]
    end
    
    subgraph Visualization
        N[Streamlit Dashboard]
    end
    
    A --> C
    B --> C
    C --> D
    D --> E
    D --> F
    D --> G
    E --> H
    F --> H
    G --> H
    G --> I
    H --> I
    H --> J
    J --> K
    K --> L
    I --> M
    J --> N
    K --> N
    L --> N
    M --> N
```

## 🛠️ Tech Stack

| Component | Technology | Why? |
|-----------|------------|------|
| **Language** | Python 3.10+ | Type hints, modern syntax |
| **Database** | DuckDB | Fast analytics, zero config, portable |
| **Transformations** | dbt-core + dbt-duckdb | SQL-based, tested, documented |
| **Validation** | Pydantic | Schema enforcement at extraction |
| **Orchestration** | Prefect + CLI | Local-first, easy to understand |
| **Dashboard** | Streamlit | Quick to build, interactive |
| **CI/CD** | GitHub Actions | Daily automated runs |
| **Linting** | Ruff | Fast, modern Python linting |

## 🚀 Quickstart

### Prerequisites

- Python 3.10 or higher
- pip or uv package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/OWNER/REPO.git
cd poland-air-quality-pipeline

# Install dependencies
pip install -e ".[dev]"

# Copy environment config
cp .env.example .env
```

### Run the Pipeline

```bash
# Option 1: Run the full pipeline
make run

# Option 2: Run step by step
make extract    # Pull data from APIs
make transform  # Run dbt models
make dashboard  # Launch Streamlit app

# Option 3: Use the CLI directly
python3 -m src.orchestration.cli run --city Warsaw --days 7
```

### Run with Docker

```bash
# Build and run the pipeline
docker-compose up pipeline

# Launch the dashboard
docker-compose up dashboard
# Open http://localhost:8501
```

### Run Tests

```bash
make test       # Run pytest
make lint       # Run ruff
make dbt-build  # Run dbt models + tests
```

## 📁 Project Structure

```
poland-air-quality-pipeline/
├── src/
│   ├── extract/          # API clients (GIOŚ, Open-Meteo)
│   ├── load/             # DuckDB loader
│   ├── orchestration/    # Prefect flows, CLI
│   ├── dashboard/        # Streamlit app
│   └── utils/            # Config, logging
├── dbt_project/
│   ├── models/
│   │   ├── staging/      # Cleaned source data
│   │   ├── intermediate/ # Combined datasets
│   │   └── marts/        # Business analytics
│   └── tests/            # dbt data tests
├── tests/                # pytest tests
├── data/
│   ├── raw/              # Extracted JSON/Parquet
│   ├── sample/           # Offline test data
│   └── air_quality.duckdb
├── docs/
│   └── HOW_IT_WORKS.md   # Technical explanation
├── .github/workflows/    # CI/CD pipelines
├── Makefile              # Common commands
└── pyproject.toml        # Dependencies
```

## 📈 Mart Models

| Model | Description |
|-------|-------------|
| `mart_daily_air_quality` | Daily PM2.5, PM10, NO2, SO2, O3 by city |
| `mart_who_exceedances` | Days exceeding WHO air quality guidelines |
| `mart_station_ranking` | Cities ranked by overall air quality score |
| `mart_pollution_weather_correlation` | Pollution vs temperature/wind analysis |

## 🧪 Data Quality

The pipeline includes **29 automated dbt tests**:

- **Uniqueness**: Station IDs, city names in rankings
- **Not null**: Required fields like dates and measurements
- **Accepted ranges**: Latitude (49-55°N), Longitude (14-24.5°E), PM values (0-1000)
- **Accepted values**: Pollutant codes (PM10, PM2.5, NO2, etc.)

Plus Pydantic validation at extraction time to catch API schema changes early.

## 🌐 Data Sources

| Source | Description | Requires Key? |
|--------|-------------|---------------|
| [GIOŚ API](https://api.gios.gov.pl) | Polish monitoring stations, real-time AQI | No |
| [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api) | European air quality forecasts | No |
| [Open-Meteo Weather](https://open-meteo.com/en/docs) | Weather data for correlation | No |

## 📚 Documentation

- **[HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)** - Technical deep-dive for interviews
- **dbt docs** - Run `make dbt-docs` to generate and browse

## 🔮 Next Steps

Ideas for extending this project:

1. **Historical analysis**: Use Open-Meteo's archive API for multi-year trends
2. **Forecasting**: Add a simple ML model to predict next-day PM2.5
3. **Alerts**: Email/Slack notifications when Warsaw exceeds limits
4. **More cities**: Expand to other European capitals for comparison
5. **Cloud deployment**: Migrate to Snowflake/BigQuery + Airflow/Dagster

## 👤 Author

**Eren Can Kilic**  
2nd-year Computer Science student at Warsaw University of Technology  
Seeking data engineering / data analyst internships

---

Built with ❤️ using DuckDB, dbt, and Streamlit
