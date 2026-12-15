-- Staging model for Open-Meteo weather data
-- Used for pollution-weather correlation analysis

with source as (
    select * from {{ source('raw', 'open_meteo_weather') }}
),

cleaned as (
    select
        city,
        latitude,
        longitude,
        try_cast(timestamp as timestamp) as measured_at,
        date_trunc('day', try_cast(timestamp as timestamp)) as measured_date,
        date_trunc('hour', try_cast(timestamp as timestamp)) as measured_hour,
        temperature_c,
        wind_speed_kmh,
        humidity_pct,
        pressure_hpa
    from source
    where timestamp is not null
)

select * from cleaned
