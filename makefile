# 1. Einmalig: 90 Tage nachladen
backfill:
	python extract/extract.py 90

# 2. Täglich: letzte 3 Tage neu laden
update:
	python extract/extract.py 3

# 3. dbt: Pakete holen, Modelle bauen und testen
transform:
	cd dbt_energy && dbt deps && dbt build --profiles-dir .

# 4. Bericht im Browser starten
dashboard:
	streamlit run app/dashboard.py

# 5. Alles nacheinander: erst update, dann transform
all: update transform
