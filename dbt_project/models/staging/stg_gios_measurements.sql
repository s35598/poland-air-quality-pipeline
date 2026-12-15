-- Staging model for GIOŚ air quality measurements
-- Parses dates and standardizes pollutant names

with source as (
    select * from {{ source('raw', 'gios_measurements') }}
),

cleaned as (
    select
        station_id,
        station_name,
        city_name,
        sensor_id,
        upper(param_code) as param_code,
        param_name,
        try_cast(date as timestamp) as measured_at,
        date_trunc('day', try_cast(date as timestamp)) as measured_date,
        date_trunc('hour', try_cast(date as timestamp)) as measured_hour,
        value as value_ug_m3,
        -- Classify measurement quality
        case
            when value is null then 'missing'
            when value < 0 then 'invalid'
            when value > 1000 then 'outlier'
            else 'valid'
        end as data_quality
    from source
    where date is not null
)

select * from cleaned
where data_quality = 'valid'
