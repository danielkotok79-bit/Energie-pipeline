# Retrieves power generation and electricity prices from the Energy Charts API
# and stores them unchanged in the DuckDB database

import requests, duckdb, sys, time, datetime as dt, pandas as pd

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
    # 1. Vollständige Adresse zusammenbauen
    url = f"{API}/{endpoint}"

    # 2. Bis zu 5 Versuche
    for attempt in range(5):
        try:
            http_answer = requests.get(url, params=params, timeout=60)

        # 3. Zeitüberschreitungs- und Verbindungsfehler? Eine Wiederholung des Vorgangs könnte zur Behebung dieser Fehler beitragen
        except (requests.Timeout, requests.ConnectionError) as error:
            print(f"Attempt {attempt+1}: {error}")
            time.sleep(10)
            continue

        # 4. Zu viele Anfragen (429)? Warten und nochmal versuchen
        if http_answer.status_code == 429:
            waiting = int(http_answer.headers.get('Retry-After', 60)) # The Energy-Charts-Docu sets the limit at 30
            time.sleep(waiting)
            continue

        # 5 Anderer Fehler, hier abbrechen (404, 500) sonst JSON-Text ins dictionary
        http_answer.raise_for_status()
        return http_answer.json()
    
    # 6. Nach 5 Versuchen immer noch 429: aufgeben
    raise RuntimeError(f"{endpoint}: gave up after 5 attempts")


def load (con,endpoint, start, end, **params):
    # 1. Daten von der API holen
    answer = get (endpoint, start=start, end=end, **params)
    loaded_at = dt.datetime.now(dt.timezone.utc)

    # 2. Metadaten aus der Antwort lesen
    unit = answer.get("unit")
    license = answer.get("license")

    # 3. Nichts geladen? Dann abbrechen, bei leerer Liste gäbe es keine Spalte
    #     'timestamp' und melt() würde mit KeyError abbrechen
    if len (answer["data"])== 0:
      return

    df = pd.json_normalize(answer["data"])
    df.columns = df.columns.str.removeprefix("values.")

    # 4. Vom breiten Format ins lange Format, eine Zeile pro Zeitpunkt UND Reihe
    df = df.melt(id_vars=["timestamp"], var_name = "reihe", value_name = "wert")

    df = df.dropna(subset=["wert"])

    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
    df['wert'] = df['wert'].astype(float)

    # 5. Metadaten als feste Spalten ergänzen
    df['endpoint'] = endpoint
    df['unit'] = unit
    df['license'] = license
    df['loaded)_at'] = loaded_at

     # 6. Spalten in die Reihenfolge der Tabelle raw.energy_charts bringen
    df = df[['endpoint', 'timestamp', 'reihe', 'wert', 'einheit', 'lizenz', 'geladen_um']]

    # 7. Frühesten und spätesten Zeitpunkt bestimmen (ohne Schleife)
    from_ = df['timestamp'].min()
    until_ = df['timestamp'].max()

    # 8. Alte Daten dieses Zeitraums löschen
    con.execute(
        'DELETE FROM raw.energy_charts WHERE endpoint = ? AND ts BETWEEN ? AND ?',
        [endpoint, from_.to_pydatetime(), until_.to_pydatetime()],
    )

    # 9. Neue Daten einfügen: DataFrame bei DuckDB unter einem Namen anmelden und mit SQL direkt einfügen
    con.register('neue_zeilen', df)
    con.execute(
        '''
        INSERT INTO raw.energy_charts
            (endpoint, ts, series_id, value, unit, license, loaded_at)
        SELECT endpoint, timestamp, reihe, wert, einheit, lizenz, geladen_um
        FROM neue_zeilen
        '''
    )
    con.unregister('neue_zeilen')

    # 10. Rückmeldung
    print(f'{endpoint} {start}..{end}: {len(df)} rows')

  
if __name__ == '__main__':
    # 1. Wie viele Tage zurück? Zahl aus der Kommandozeile, sonst 3
    if len(sys.argv) > 1:
        number_days = int(sys.argv[1])
    else:
        number_days = 3

    # 2. Datenbank öffnen und Tabelle anlegen (falls noch nicht da)
    con = duckdb.connect(DB)
    con.execute(DDL)

    # 3. Ersten Tag berechnen
    today = dt.date.today()
    day = today - dt.timedelta(days=number_days)

    # 4. In Stücken von höchstens 7 Tagen laden
    while tag <= today:
        # 4a. Letzter Tag dieses Stücks (nie später als heute)
        piece_end = min(tag + dt.timedelta(days=6), today)

        # 4b. Datum als Text 'JJJJ-MM-TT' für die API
        from_text = day.isoformat()
        until_text = piece_end.isoformat()

        # 4c. Erzeugung und Preise laden
        load(con, 'public_power', from_text, until_text, country='de')
        load(con, 'price', from_text, until_text, bzn='DE-LU')

        # 4d. Weiter zum nächsten Stück
        tag = piece_end + dt.timedelta(days=1)

        # 4e. Kommt noch ein Stück? Dann Pause wegen Anfragelimit
        if day <= today:
            time.sleep(35)