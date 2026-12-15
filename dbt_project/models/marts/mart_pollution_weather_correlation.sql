-- Mart: Pollution vs Weather correlation analysis
-- Shows how weather conditions affect air quality

with hourly as (
    select * from {{ ref('int_air_quality_weather') }}
),

daily_correlation as (
    select
        city,
        date_trunc('day', measured_hour) as measurement_date,
        -- Average pollution
        avg(pm25_ug_m3) as pm25_avg,
        avg(pm10_ug_m3) as pm10_avg,
        avg(no2_ug_m3) as no2_avg,
        -- Average weather
        avg(temperature_c) as temp_avg,
        avg(wind_speed_kmh) as wind_avg,
        avg(humidity_pct) as humidity_avg,
        avg(pressure_hpa) as pressure_avg,
        -- Weather extremes
        min(temperature_c) as temp_min,
        max(temperature_c) as temp_max,
        min(wind_speed_kmh) as wind_min,
        max(wind_speed_kmh) as wind_max,
        -- Count by weather category
        count(case when wind_category = 'calm' then 1 end) as calm_hours,
        count(case when wind_category = 'strong' then 1 end) as strong_wind_hours,
        count(case when temp_category = 'freezing' then 1 end) as freezing_hours,
        count(*) as total_hours
    from hourly
    group by city, date_trunc('day', measured_hour)
),

with_analysis as (
    select
        *,
        -- Wind impact on pollution (hypothesis: strong wind disperses pollution)
        case
            when wind_avg < 5 then 'stagnant'
            when wind_avg < 15 then 'moderate_dispersion'
            else 'good_dispersion'
        end as wind_dispersion_category,
        -- Temperature inversion risk (cold + calm = pollution trap)
        case
            when temp_avg < 5 and wind_avg < 5 then 'high_inversion_risk'
            when temp_avg < 10 and wind_avg < 10 then 'moderate_inversion_risk'
            else 'low_inversion_risk'
        end as inversion_risk,
        -- Heating season flag (more heating = more pollution)
        case
            when temp_avg < 15 then true
            else false
        end as heating_season
    from daily_correlation
)

select * from with_analysis
