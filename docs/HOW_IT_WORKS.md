# How It Works

A simple guide to understand this data pipeline - written for interviews!

## What Is This Project?

This is an **ELT (Extract, Load, Transform) pipeline** that collects air quality data from Polish monitoring stations, stores it in a database, transforms it into useful analytics, and displays it in a dashboard.

## ELT vs ETL - What's the Difference?

**ETL (Extract, Transform, Load):**
- Traditional approach
- Transform data *before* loading it into the database
- Good when storage is expensive or limited

**ELT (Extract, Load, Transform):**
- Modern approach (what we use!)
- Load raw data first, *then* transform it
- Why? Because:
  1. Storage is cheap now (we use DuckDB, it's free!)
  2. We keep the raw data - we can always re-transform if we made a mistake
  3. Transformations in SQL (dbt) are easier to test and document
  4. If business requirements change, we don't need to re-extract

## The Tech Stack Explained

### DuckDB - Our Database

**What is it?** A lightweight, embedded database that runs in your laptop (no server needed!).

**Why DuckDB?**
- **Fast**: Optimized for analytics (reading lots of data at once)
- **Simple**: No need to install PostgreSQL or manage a database server
- **Free**: Perfect for a portfolio project
- **Portable**: The whole database is one file you can share

**When would you NOT use it?** For production systems with many users writing data simultaneously.

### dbt (Data Build Tool) - Our Transformation Layer

**What is it?** A tool that lets you transform data using SQL, with testing and documentation built-in.

**Why dbt?**
- Write SQL, not Python - SQL is easier to review and understand
- Built-in testing (check that data is not null, values are in range)
- Auto-generated documentation
- Industry standard - companies love it!

**Key concepts:**
- **Models**: SQL files that create tables/views
- **Sources**: Raw data we start with
- **Tests**: Checks that our data is correct

### The Medallion Architecture

We organize data in layers, like medals:

```
🥉 RAW (Bronze)     →    🥈 STAGING (Silver)    →    🥇 MARTS (Gold)
   Raw JSON files         Cleaned, typed data         Business analytics
   Exactly as received    Validated, deduplicated     Ready for dashboards
```

**Why layers?**
1. **Debugging**: If something breaks, we can trace back
2. **Reprocessing**: We can re-run transformations without re-extracting
3. **Separation of concerns**: Each layer has one job

## Incremental Loading

**Problem**: APIs rate-limit us. We can't download all historical data every day.

**Solution**: Incremental loading - only get *new* data since our last run.

```python
# Instead of: "Give me everything"
# We ask: "Give me data since yesterday"
```

**Why it matters:**
- Faster runs (seconds vs hours)
- Less API calls (avoid rate limits)
- Lower costs (if APIs charge per call)

## Data Quality with Pydantic

**What is Pydantic?** A Python library for data validation.

**What we validate:**
```python
class GIOSStation(BaseModel):
    id: int                    # Must be an integer
    station_name: str          # Must be a string
    latitude: float            # Must be a number
```

If the API sends bad data, we catch it immediately instead of discovering problems later in the dashboard.

## dbt Tests

We test our data at multiple points:

**Schema tests** (in YAML files):
```yaml
- name: pm25_avg
  tests:
    - not_null
    - accepted_range:
        min_value: 0
        max_value: 1000
```

**What we check:**
- `not_null`: Required fields exist
- `unique`: No duplicate IDs
- `accepted_range`: Values make sense (pollution can't be negative!)
- `accepted_values`: Only valid categories (PM10, PM2.5, etc.)

## WHO Guidelines - The Business Logic

The World Health Organization sets air quality limits:

| Pollutant | Daily Limit | Why It Matters |
|-----------|-------------|----------------|
| PM2.5     | 15 µg/m³   | Fine particles reach deep into lungs |
| PM10      | 45 µg/m³   | Larger particles, still harmful |
| NO2       | 25 µg/m³   | From traffic, respiratory issues |

Our pipeline counts **exceedance days** - days when pollution exceeded these safe limits.

## The Data Flow (Step by Step)

```
1. EXTRACT
   📡 Call GIOŚ API → Get station list
   📡 For each station → Get sensor data
   📡 For each sensor → Get measurements
   💾 Save as JSON files

2. LOAD
   📂 Read JSON files
   🦆 Load into DuckDB (raw schema)

3. TRANSFORM (dbt)
   📊 Staging: Clean dates, standardize names
   📊 Intermediate: Join data sources
   📊 Marts: Calculate daily averages, rankings

4. VISUALIZE
   📈 Streamlit reads from marts
   📈 Shows charts, maps, rankings
```

## Common Interview Questions

**Q: Why not just use Python for transformations?**
A: SQL is more readable for data transformations, and dbt adds testing/documentation. But Python is great for extraction (API calls, parsing JSON).

**Q: What if the API is down?**
A: We use retry logic with exponential backoff. Wait 2 seconds, then 4, then 8. We also have sample data for offline development.

**Q: How would you scale this?**
A: Replace DuckDB with a cloud warehouse (BigQuery, Snowflake). Replace Prefect local with Prefect Cloud. Add more sophisticated orchestration (Airflow/Dagster for complex dependencies).

**Q: What's the hardest part of this project?**
A: Data quality! Real-world APIs have missing data, changing schemas, and inconsistent formats. That's why we validate everything.

## Running the Project Yourself

```bash
# Install
pip install -e .

# Run the full pipeline
make run

# Or step by step:
make extract    # Pull data from APIs
make transform  # Run dbt models
make dashboard  # Launch Streamlit

# Test everything
make test
make lint
```

## What I Learned

1. **Data quality is 80% of the work** - APIs are messy
2. **Testing saves time** - Catch errors before the dashboard breaks
3. **Documentation matters** - Future me (and interviewers) will thank present me
4. **Keep it simple** - Start small, add complexity only when needed

---

*Built by Eren Can Kilic as a portfolio project for data engineering internships.*
