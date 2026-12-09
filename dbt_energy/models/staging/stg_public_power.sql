-- models/staging/stg_public_power.sql
-- Staging = nur umbenennen, Typen setzen, filtern. Keine Geschäftslogik.
select
    timezone('UTC', ts)           as ts_utc,          -- 1. Zeit in UTC (zum Rechnen)
    timezone('Europe/Berlin', ts) as ts_local,        -- 2. deutsche Ortszeit (zum Anzeigen)
    series_id                     as production_type, -- 3. verständlicher Name
    value                         as power_value,
    unit
from {{ source('raw', 'energy_charts') }}            -- 4. die Rohtabelle
where endpoint = 'public_power'                       -- 5. nur Erzeugungsdaten
  and value is not null                               -- 6. fehlende Werte weg