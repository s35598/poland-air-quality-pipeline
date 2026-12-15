-- Mart: Daily air quality metrics by city
-- Core analytics table for dashboard

with hourly as (
    select * from {{ ref('int_hourly_air_quality') }}
),

daily_aggregates as (
    select
        city,
        date_trunc('day', measured_hour) as measurement_date,
        -- PM10 metrics
        avg(pm10_ug_m3) as pm10_avg,
        max(pm10_ug_m3) as pm10_max,
        min(pm10_ug_m3) as pm10_min,
        -- PM2.5 metrics
        avg(pm25_ug_m3) as pm25_avg,
        max(pm25_ug_m3) as pm25_max,
        min(pm25_ug_m3) as pm25_min,
        -- NO2 metrics
        avg(no2_ug_m3) as no2_avg,
        max(no2_ug_m3) as no2_max,
        -- SO2 metrics
        avg(so2_ug_m3) as so2_avg,
        -- O3 metrics
        avg(o3_ug_m3) as o3_avg,
        max(o3_ug_m3) as o3_max,
        -- Measurement quality
        count(*) as measurement_count,
        count(pm10_ug_m3) as pm10_readings,
        count(pm25_ug_m3) as pm25_readings
    from hourly
    group by city, date_trunc('day', measured_hour)
)

select
    *,
    -- Data completeness (24 hours expected per day)
    round(measurement_count / 24.0 * 100, 1) as data_completeness_pct,
    -- Extract date parts for filtering
    extract(year from measurement_date) as year,
    extract(month from measurement_date) as month,
    extract(dow from measurement_date) as day_of_week,
    case extract(dow from measurement_date)
        when 0 then 'Sunday'
        when 1 then 'Monday'
        when 2 then 'Tuesday'
        when 3 then 'Wednesday'
        when 4 then 'Thursday'
        when 5 then 'Friday'
        when 6 then 'Saturday'
    end as day_name
from daily_aggregates
