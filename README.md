# Energie-pipeline
Die Pipeline ruft täglich aus der Energy-Charts-API die Stromerzeugung in Deutschland nach Quellen sowie die Day-Ahead-Preise ab. Die Daten landen in DuckDB, laufen durch dbt und Tests, und am Ende beantwortet ein Streamlit-Bericht eine Geschäftsfrage: Wann ist Strom in Deutschland am billigsten, und wie hängt das vom Anteil von Sonne und Wind ab?
