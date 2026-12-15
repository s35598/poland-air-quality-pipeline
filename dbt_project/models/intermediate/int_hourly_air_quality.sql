-- Intermediate model: Hourly air quality by city
-- Combines GIOŚ and Open-Meteo data at hourly granularity

with gios_hourly as (
    select
        city_name as city,
        measured_hour,
        avg(case when param_code = 'PM10' then value_ug_m3 end) as pm10_ug_m3,
        avg(case when param_code in ('PM2.5', 'PM25') then value_ug_m3 end) as pm25_ug_m3,
        avg(case when param_code = 'NO2' then value_ug_m3 end) as no2_ug_m3,
        avg(case when param_code = 'SO2' then value_ug_m3 end) as so2_ug_m3,
        avg(case when param_code = 'O3' then value_ug_m3 end) as o3_ug_m3,
        'gios' as data_source
    from {{ ref('stg_gios_measurements') }}
    where city_name is not null
    group by city_name, measured_hour
),

open_meteo_hourly as (
    select
        city,
        measured_hour,
        avg(pm10_ug_m3) as pm10_ug_m3,
        avg(pm25_ug_m3) as pm25_ug_m3,
        avg(no2_ug_m3) as no2_ug_m3,
        avg(so2_ug_m3) as so2_ug_m3,
        avg(o3_ug_m3) as o3_ug_m3,
        'open_meteo' as data_source
    from {{ ref('stg_open_meteo_air_quality') }}
    group by city, measured_hour
),

combined as (
    select * from gios_hourly
    union all
    select * from open_meteo_hourly
),

aggregated as (
    select
        city,
        measured_hour,
        avg(pm10_ug_m3) as pm10_ug_m3,
        avg(pm25_ug_m3) as pm25_ug_m3,
        avg(no2_ug_m3) as no2_ug_m3,
        avg(so2_ug_m3) as so2_ug_m3,
        avg(o3_ug_m3) as o3_ug_m3,
        count(distinct data_source) as source_count
    from combined
    group by city, measured_hour
)

select * from aggregated
