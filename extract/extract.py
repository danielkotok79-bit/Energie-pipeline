# Holt Stromerzeugung und Strompreise von der Energy-Charts-API
# und speichert sie unverändert in der DuckDB-Datenbank.

import requests, duckdb, sys, time, datetime as dt

# Konstanten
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

def get (endpoint, **params):
    
