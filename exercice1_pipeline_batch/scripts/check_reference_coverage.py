
from pathlib import Path
import pandas as pd

from profile_data import load_csv, DATA_DIR

# Chargement des référentiels
marches = load_csv(DATA_DIR / "marches_ref.csv")
conversions = load_csv(DATA_DIR / "unites_conversion.csv")

# Chargement des relevés mensuels
files = sorted(DATA_DIR.glob("releves_prix_*.csv"))

dataframes = []

for file_path in files:
    df = load_csv(file_path)
    dataframes.append(df)

data = pd.concat(dataframes, ignore_index=True)


print("\n========== CONTROLE DES PRODUITS ==========")

produits_references = {
    "maïs",
    "riz importé",
    "riz local",
    "sorgho",
    "mil",
    "haricot (niébé)",
    "gari",
    "igname",
    "huile de palme",
    "tomate fraîche",
}

produits_observes = (
    data["produit"]
    .dropna()
    .str.strip()
    .str.casefold()
    .value_counts()
)

for produit, nombre in produits_observes.items():
    statut = (
        "REFERENCE"
        if produit in produits_references
        else "ALIAS A TRAITER"
    )
    print(f"{produit:25} | {nombre:4} | {statut}")


print("\n========== CONTROLE DES UNITES ==========")

unites_connues = set(
    conversions["unite"].dropna().str.strip().str.casefold()
)

unites_observees = (
    data["unite"]
    .dropna()
    .str.strip()
    .str.casefold()
    .value_counts()
)

for unite, nombre in unites_observees.items():
    statut = "REFERENCE" if unite in unites_connues else "A NORMALISER OU REJETER"
    print(f"{unite:25} | {nombre:4} | {statut}")


print("\n========== CONTROLE DES MARCHES ==========")

marches_connus = set(
    marches["code_marche"]
    .dropna()
    .str.strip()
    .str.upper()
)

marches_observes = (
    data["code_marche"]
    .dropna()
    .str.strip()
    .str.upper()
    .value_counts()
)

for code, nombre in marches_observes.items():
    statut = "REFERENCE" if code in marches_connus else "INCONNU"
    print(f"{code:15} | {nombre:4} | {statut}")


print("\n========== FIN DU CONTROLE ==========")
