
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

print("\n========== EXEMPLES DE PRIX ==========")

print(data[["prix", "devise"]].head(25).to_string(index=False))

print("\n========== VALEURS DE DEVISES ==========")

print(data["devise"].value_counts(dropna=False).to_string())

print("\n========== PRIX CONTENANT DES CARACTERES NON NUMERIQUES ==========")

prix_texte = data[
    data["prix"].notna()
    & data["prix"].astype(str).str.contains(
        r"[^\d.,\s]", regex=True
    )
]

print(
    prix_texte[["prix", "devise", "fichier_source"]]
    .head(20)
    .to_string(index=False)
)

print("\n========== FIN DE L'INSPECTION ==========")
