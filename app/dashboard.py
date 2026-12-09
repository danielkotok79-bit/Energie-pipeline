# app/dashboard.py
# Start im Hauptordner mit:  streamlit run app/dashboard.py

import duckdb
import streamlit as st


# 1. Datenbank nur zum Lesen öffnen
con = duckdb.connect('data/energy.duckdb', read_only=True)

# 2. Überschrift und Quellenangabe
st.title('When is electricity cheapest in Germany?')
st.caption('Data: energy-charts.info (license as stated in the API response)')


# 3. Diagramm 1: Durchschnittspreis je Stunde des Tages
st.subheader('Average day-ahead price by hour of day')

sql_preis_je_stunde = '''
    select hour(hour_local) as hour, avg(price_eur_mwh) as price
    from fct_energy_hourly
    group by 1
    order by 1
'''
preis_je_stunde = con.sql(sql_preis_je_stunde).df()
st.bar_chart(preis_je_stunde, x='hour', y='price')


# 4. Diagramm 2: Preis im Vergleich zum Solaranteil
st.subheader('Price vs. solar share of load')

sql_preis_und_solar = 'select solar_share, price_eur_mwh from fct_energy_hourly'
preis_und_solar = con.sql(sql_preis_und_solar).df()
st.scatter_chart(preis_und_solar, x='solar_share', y='price_eur_mwh')


# 5. Diagramm 3: Stunden mit negativem Preis pro Woche
st.subheader('Hours with a negative price per week')

sql_negative_stunden = '''
    select date_trunc('week', hour_local) as week, count(*) as hours
    from fct_energy_hourly
    where price_eur_mwh < 0
    group by 1
    order by 1
'''
negative_stunden = con.sql(sql_negative_stunden).df()
st.bar_chart(negative_stunden, x='week', y='hours')