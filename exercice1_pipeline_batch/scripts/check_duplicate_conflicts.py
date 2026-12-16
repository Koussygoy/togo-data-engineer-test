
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

data["date_saisie"] = pd.to_datetime(
    data["date_saisie"],
    errors="coerce"
)

duplicates = data[
    data.duplicated(subset=["releve_id"], keep=False)
].copy()

conflicts = []

for releve_id, group in duplicates.groupby("releve_id"):

    different_versions = group.drop_duplicates(
        subset=[
            "date_releve",
            "code_marche",
            "produit",
            "unite",
            "prix",
            "devise"
        ]
    )

    if len(different_versions) > 1:

        latest_date = different_versions["date_saisie"].max()

        latest_versions = different_versions[
            different_versions["date_saisie"] == latest_date
        ]

        if len(latest_versions) > 1:
            conflicts.append(releve_id)

print("\n========== CONTROLE DES CONFLITS ==========")
print(f"Groupes avec plusieurs versions : {sum(1 for _, g in duplicates.groupby('releve_id') if len(g.drop_duplicates(subset=['date_releve', 'code_marche', 'produit', 'unite', 'prix', 'devise'])) > 1)}")
print(f"Groupes avec plusieurs versions à la date la plus récente : {len(conflicts)}")

if conflicts:
    print("\nIdentifiants à examiner :")
    print(conflicts)
else:
    print("\nAucun conflit de date de saisie détecté.")
