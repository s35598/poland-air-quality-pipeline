-- Mart: Station/City ranking by air quality
-- Ranks cities by pollution levels for comparison

with daily as (
    select * from {{ ref('mart_daily_air_quality') }}
),

city_summary as (
    select
        city,
        -- Overall metrics
        count(*) as days_with_data,
        min(measurement_date) as first_measurement,
        max(measurement_date) as last_measurement,
        -- PM2.5 summary
        avg(pm25_avg) as pm25_overall_avg,
        max(pm25_max) as pm25_peak,
        percentile_cont(0.5) within group (order by pm25_avg) as pm25_median,
        -- PM10 summary
        avg(pm10_avg) as pm10_overall_avg,
        max(pm10_max) as pm10_peak,
        percentile_cont(0.5) within group (order by pm10_avg) as pm10_median,
        -- NO2 summary
        avg(no2_avg) as no2_overall_avg,
        max(no2_max) as no2_peak,
        -- Average data completeness
        avg(data_completeness_pct) as avg_data_completeness
    from daily
    group by city
),

exceedance_summary as (
    select
        city,
        sum(pm25_exceeds_who) as pm25_exceedance_days,
        sum(pm10_exceeds_who) as pm10_exceedance_days,
        sum(no2_exceeds_who) as no2_exceedance_days,
        count(*) as total_days
    from {{ ref('mart_who_exceedances') }}
    group by city
),

ranked as (
    select
        cs.*,
        es.pm25_exceedance_days,
        es.pm10_exceedance_days,
        es.no2_exceedance_days,
        es.total_days,
        -- Exceedance percentages
        round(es.pm25_exceedance_days::float / nullif(es.total_days, 0) * 100, 1) as pm25_exceedance_pct,
        round(es.pm10_exceedance_days::float / nullif(es.total_days, 0) * 100, 1) as pm10_exceedance_pct,
        -- Rankings (lower is better/cleaner)
        rank() over (order by cs.pm25_overall_avg nulls last) as pm25_rank,
        rank() over (order by cs.pm10_overall_avg nulls last) as pm10_rank,
        rank() over (order by cs.no2_overall_avg nulls last) as no2_rank,
        -- Air quality score (0-100, higher is better)
        case
            when cs.pm25_overall_avg is null then null
            else greatest(0, least(100,
                100 - (cs.pm25_overall_avg / 50.0 * 50) - (cs.pm10_overall_avg / 100.0 * 30) - (coalesce(cs.no2_overall_avg, 0) / 50.0 * 20)
            ))
        end as air_quality_score
    from city_summary cs
    left join exceedance_summary es on cs.city = es.city
)

select
    *,
    rank() over (order by air_quality_score desc nulls last) as overall_rank,
    case
        when air_quality_score >= 80 then 'Excellent'
        when air_quality_score >= 60 then 'Good'
        when air_quality_score >= 40 then 'Moderate'
        when air_quality_score >= 20 then 'Poor'
        else 'Very Poor'
    end as air_quality_grade
from ranked
order by overall_rank
