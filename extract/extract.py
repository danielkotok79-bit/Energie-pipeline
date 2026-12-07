# Retrieves power generation and electricity prices from the Energy Charts API
# and stores them unchanged in the DuckDB database

import requests, duckdb, sys, time, datetime as dt

#constants
API = "https://api.energy-charts.info/v2"
DB = "data/energy.duckdb"

DDL =""" 
CREATE SCHEMA IF NOT EXISTS raw;
CREATE TABLE IF NOT EXISTS raw.energy_charts (
endpoint VARCHAR,
ts TIMESTAMPTZ,
series_id VARCHAR,
value DOUBLE,
unit VARCHAR,
license VARCHAR,
loaded_at TIMESTAMPTZ
);
"""

def get(endpoint, **params):
    # Full URL
    url = f"{API}/{endpoint}"

    for attempt in range(5):
        try:
            http_answer = requests.get(url, params=params, timeout=60)

        # Timeout and no connection errors? Repeating the process could help resolve these errors.
        except (requests.Timeout, requests.ConnectionError) as error:
            print(f"Attempt {attempt+1}: {error}")
            time.sleep(10)
            continue

        # Too many requests? (429)
        if http_answer.status_code == 429:
            waiting = int(http_answer.headers.get('Retry-After', 60)) # The Energy-Charts-Docu sets the limit at 30
            time.sleep(waiting)
            continue

        # Another error? (404, 500) then stop here
        http_answer.raise_for_status()
        return http_answer.json()

    raise RuntimeError(f"{endpoint}: gave up after 5 attempts")


def load (con,endpoint, start, end, **params):
    answer = get (endpoint, start=start, end=end, **params)
    loaded_at = dt.datetime.now(dt.timezone.utc)

    unit = answer.get("unit")
    license = answer.get("license")

    lines=[]
    