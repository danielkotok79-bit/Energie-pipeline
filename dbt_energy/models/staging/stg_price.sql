-- models/staging/stg_price.sql (so wie der Plan es beschreibt)
select
    timezone('UTC', ts)           as ts_utc,
    timezone('Europe/Berlin', ts) as ts_local,
    series_id                     as production_type,
    value                         as price_eur_mwh,   -- einziger Unterschied: Spaltenname
    unit
from {{ source('raw', 'energy_charts') }}
where endpoint = 'price'
  and value is not null