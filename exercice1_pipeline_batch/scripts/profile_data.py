
from pathlib import Path
from io import StringIO

import pandas as pd

from inspect_data import detect_encoding, detect_separator

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "inbox"


def load_csv(file_path):
    """Charge un CSV en détectant son encodage et son séparateur."""
    content, encoding = detect_encoding(file_path)
    separator = detect_separator(content)

    return pd.read_csv(
        StringIO(content),
        sep=separator,
        dtype=str
    )


def main():
    files = sorted(DATA_DIR.glob("releves_prix_*.csv"))

    dataframes = []

    for file_path in files:
        df = load_csv(file_path)
        df["fichier_source"] = file_path.name
        dataframes.append(df)

    all_data = pd.concat(dataframes, ignore_index=True)

    print("\n========== PROFIL GENERAL ==========")
    print(f"Nombre total de relevés : {len(all_data)}")
    print(f"Nombre d'identifiants distincts : {all_data['releve_id'].nunique()}")
    print(
        "Nombre de lignes avec un identifiant répété : "
        f"{all_data['releve_id'].duplicated(keep=False).sum()}"
    )
    print(
        "Nombre d'identifiants présents plusieurs fois : "
        f"{all_data.loc[all_data['releve_id'].duplicated(keep=False), 'releve_id'].nunique()}"
    )

    print("\n========== VARIANTES DE PRODUITS ==========")
    print(all_data["produit"].value_counts(dropna=False).to_string())

    print("\n========== VARIANTES DE DEVISES ==========")
    print(all_data["devise"].value_counts(dropna=False).to_string())

    print("\n========== VARIANTES D'UNITES ==========")
    print(all_data["unite"].value_counts(dropna=False).to_string())

    print("\n========== VARIANTES DE CODES MARCHES ==========")
    print(all_data["code_marche"].value_counts(dropna=False).to_string())

    print("\n========== VALEURS MANQUANTES ==========")
    print(all_data.isna().sum().to_string())

    print("\n========== DOUBLONS PAR FICHIER ==========")
    for filename, group in all_data.groupby("fichier_source"):
        duplicates = group["releve_id"].duplicated(keep=False).sum()
        print(f"{filename} : {duplicates} lignes concernées")


if __name__ == "__main__":
    main()
