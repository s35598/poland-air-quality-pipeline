-- Staging model for GIOŚ monitoring stations
-- Cleans and standardizes station data

with source as (
    select * from {{ source('raw', 'gios_stations') }}
),

cleaned as (
    select
        id as station_id,
        station_name,
        try_cast(gegr_lat as double) as latitude,
        try_cast(gegr_lon as double) as longitude,
        city_id,
        city_name,
        commune_name,
        province_name,
        -- Derive region for grouping
        case
            when province_name ilike '%mazowieckie%' then 'Central'
            when province_name ilike '%małopolskie%' then 'South'
            when province_name ilike '%śląskie%' then 'South'
            when province_name ilike '%dolnośląskie%' then 'West'
            when province_name ilike '%wielkopolskie%' then 'West'
            when province_name ilike '%pomorskie%' then 'North'
            when province_name ilike '%zachodniopomorskie%' then 'North'
            when province_name ilike '%warmińsko-mazurskie%' then 'North'
            when province_name ilike '%lubelskie%' then 'East'
            when province_name ilike '%podkarpackie%' then 'East'
            else 'Other'
        end as region
    from source
    where id is not null
)

select * from cleaned
