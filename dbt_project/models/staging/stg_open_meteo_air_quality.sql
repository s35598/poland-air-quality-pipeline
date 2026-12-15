-- Staging model for Open-Meteo air quality data
-- Standardizes column names and types

with source as (
    select * from {{ source('raw', 'open_meteo_air_quality') }}
),

cleaned as (
    select
        city,
        latitude,
        longitude,
        try_cast(timestamp as timestamp) as measured_at,
        date_trunc('day', try_cast(timestamp as timestamp)) as measured_date,
        date_trunc('hour', try_cast(timestamp as timestamp)) as measured_hour,
        pm10 as pm10_ug_m3,
        pm2_5 as pm25_ug_m3,
        no2 as no2_ug_m3,
        o3 as o3_ug_m3,
        so2 as so2_ug_m3
    from source
    where timestamp is not null
)

select * from cleaned
