-- tests/assert_hours_per_day.sql
-- Ein ganzer Ortstag hat 23, 24 oder 25 Stunden (Zeitumstellung).
-- Der Test gibt die Tage zurück, die NICHT passen. Leeres Ergebnis = bestanden.
with days as (
    select cast(hour_local as date) as day_local,      -- 1. Ortszeit zu Datum
           count(*)                 as hours           -- 2. Stunden pro Tag zählen
    from {{ ref('fct_energy_hourly') }}
    group by 1
)
select *
from days
where day_local < current_date                         -- 3. heute ist noch nicht fertig
  and day_local > (select min(day_local) from days)    -- 4. erster Tag oft unvollständig
  and hours not between 23 and 25                      -- 5. alles außer 23–25 ist ein Fehler