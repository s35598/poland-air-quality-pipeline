-- Mart: WHO Air Quality Guideline exceedance tracking
-- WHO 2021 AQG guidelines (24-hour means):
-- - PM2.5: 15 µg/m³
-- - PM10: 45 µg/m³
-- - NO2: 25 µg/m³
-- - O3: 100 µg/m³ (8-hour mean)

with daily as (
    select * from {{ ref('mart_daily_air_quality') }}
),

exceedances as (
    select
        city,
        measurement_date,
        year,
        month,
        day_of_week,
        pm25_avg,
        pm10_avg,
        no2_avg,
        o3_avg,
        -- WHO Guideline thresholds
        15.0 as who_pm25_threshold,
        45.0 as who_pm10_threshold,
        25.0 as who_no2_threshold,
        100.0 as who_o3_threshold,
        -- Exceedance flags
        case when pm25_avg > 15 then 1 else 0 end as pm25_exceeds_who,
        case when pm10_avg > 45 then 1 else 0 end as pm10_exceeds_who,
        case when no2_avg > 25 then 1 else 0 end as no2_exceeds_who,
        case when o3_avg > 100 then 1 else 0 end as o3_exceeds_who,
        -- Severity levels
        case
            when pm25_avg is null then 'No data'
            when pm25_avg <= 15 then 'Good (WHO compliant)'
            when pm25_avg <= 25 then 'Moderate'
            when pm25_avg <= 50 then 'Unhealthy for sensitive'
            when pm25_avg <= 75 then 'Unhealthy'
            else 'Very unhealthy'
        end as pm25_level,
        case
            when pm10_avg is null then 'No data'
            when pm10_avg <= 45 then 'Good (WHO compliant)'
            when pm10_avg <= 90 then 'Moderate'
            when pm10_avg <= 180 then 'Unhealthy for sensitive'
            else 'Unhealthy'
        end as pm10_level,
        -- Total exceedance count
        (case when pm25_avg > 15 then 1 else 0 end +
         case when pm10_avg > 45 then 1 else 0 end +
         case when no2_avg > 25 then 1 else 0 end +
         case when o3_avg > 100 then 1 else 0 end) as total_exceedances
    from daily
)

select * from exceedances
