-- models/marts/fct_energy_hourly.sql
{{ config(materialized='incremental', unique_key='hour_utc',
          incremental_strategy='delete+insert') }}       -- 0. erst ab Tag 5

-- 1. Erzeugung: 15-Minuten-Werte zu Stunden mitteln, je Quelle
with power as (
    select date_trunc('hour', ts_utc) as hour_utc,       -- 1a. auf volle Stunde abrunden
           min(ts_local)              as hour_local,     -- 1b. Ortszeit dieser Stunde
           production_type,
           avg(power_value)           as power_avg       -- 1c. Durchschnitt der 4 Werte
    from {{ ref('stg_public_power') }}
    {% if is_incremental() %}                            -- 1d. ab Tag 5: nur letzte 3 Tage
    where ts_utc >= (select max(hour_utc) - interval 3 day from {{ this }})
    {% endif %}
    group by 1, 3                                        -- 1e. je Stunde und Quelle
),

-- 2. Preis: ebenfalls auf Stunden mitteln
price as (
    select date_trunc('hour', ts_utc) as hour_utc,
           avg(price_eur_mwh)         as price_eur_mwh
    from {{ ref('stg_price') }}
    {% if is_incremental() %}
    where ts_utc >= (select max(hour_utc) - interval 3 day from {{ this }})
    {% endif %}
    group by 1
)

-- 3. Eine Zeile pro Stunde: Quellen werden zu Spalten, Preis daneben
select
    p.hour_utc,
    min(p.hour_local)                                            as hour_local,
    sum(power_avg) filter (where production_type = 'solar')      as solar,
    sum(power_avg) filter (where production_type like 'wind%')   as wind,
    sum(power_avg) filter (where production_type = 'load')       as load,
    any_value(pr.price_eur_mwh)                                  as price_eur_mwh,
    solar / load                                                 as solar_share  -- 4. Anteil Sonne
from power p
left join price pr using (hour_utc)                              -- 5. Preis dazuholen
group by p.hour_utc