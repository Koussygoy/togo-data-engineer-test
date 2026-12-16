
from pathlib import Path
import pandas as pd

from profile_data import load_csv, DATA_DIR

files = sorted(DATA_DIR.glob("releves_prix_*.csv"))

dataframes = []

for file_path in files:
    df = load_csv(file_path)
    df["fichier_source"] = file_path.name
    dataframes.append(df)

data = pd.concat(dataframes, ignore_index=True)

duplicates = data[
    data.duplicated(subset=["releve_id"], keep=False)
].copy()

duplicates["date_saisie"] = pd.to_datetime(
    duplicates["date_saisie"],
    errors="coerce"
)

print("\n========== IDENTIFIANTS REPETES ==========")
print(f"Nombre d'identifiants concernés : {duplicates['releve_id'].nunique()}")
print(f"Nombre de lignes concernées : {len(duplicates)}")

print("\n========== EXEMPLES DE CORRECTIONS ==========")

for releve_id, group in duplicates.groupby("releve_id"):
    print(f"\nIdentifiant : {releve_id}")

    columns = [
        "fichier_source",
        "date_releve",
        "produit",
        "prix",
        "devise",
        "date_saisie"
    ]

    print(
        group[columns]
        .sort_values("date_saisie")
        .to_string(index=False)
    )

    # Afficher seulement les 5 premiers identifiants
    if releve_id == duplicates["releve_id"].drop_duplicates().iloc[4]:
        break
