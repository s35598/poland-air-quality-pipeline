-- Intermediate model: Air quality combined with weather data
-- For pollution-weather correlation analysis

with air_quality as (
    select * from {{ ref('int_hourly_air_quality') }}
),

weather as (
    select
        city,
        measured_hour,
        avg(temperature_c) as temperature_c,
        avg(wind_speed_kmh) as wind_speed_kmh,
        avg(humidity_pct) as humidity_pct,
        avg(pressure_hpa) as pressure_hpa
    from {{ ref('stg_open_meteo_weather') }}
    group by city, measured_hour
),

joined as (
    select
        aq.city,
        aq.measured_hour,
        aq.pm10_ug_m3,
        aq.pm25_ug_m3,
        aq.no2_ug_m3,
        aq.so2_ug_m3,
        aq.o3_ug_m3,
        w.temperature_c,
        w.wind_speed_kmh,
        w.humidity_pct,
        w.pressure_hpa,
        -- Wind category for analysis
        case
            when w.wind_speed_kmh is null then 'unknown'
            when w.wind_speed_kmh < 5 then 'calm'
            when w.wind_speed_kmh < 15 then 'light'
            when w.wind_speed_kmh < 30 then 'moderate'
            else 'strong'
        end as wind_category,
        -- Temperature category
        case
            when w.temperature_c is null then 'unknown'
            when w.temperature_c < 0 then 'freezing'
            when w.temperature_c < 10 then 'cold'
            when w.temperature_c < 20 then 'mild'
            else 'warm'
        end as temp_category
    from air_quality aq
    left join weather w
        on aq.city = w.city
        and aq.measured_hour = w.measured_hour
)

select * from joined
