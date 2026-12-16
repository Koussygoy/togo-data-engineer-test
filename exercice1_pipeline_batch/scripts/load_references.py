
from pathlib import Path

import pandas as pd

from profile_data import load_csv


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "inbox"


def load_market_references():
    file_path = DATA_DIR / "marches_ref.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    markets = load_csv(file_path)

    markets["code_marche"] = (
        markets["code_marche"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    return markets


def load_unit_conversions():
    file_path = DATA_DIR / "unites_conversion.csv"

    if not file_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    conversions = load_csv(file_path)

    conversions["produit"] = (
        conversions["produit"].astype(str).str.strip()
    )

    conversions["unite"] = (
        conversions["unite"].astype(str).str.strip().str.lower()
    )

    return conversions


if __name__ == "__main__":
    markets = load_market_references()
    conversions = load_unit_conversions()

    print("========== MARCHES DE REFERENCE ==========")
    print(markets.head())
    print("Nombre de marchés :", len(markets))

    print("\n========== UNITES DE CONVERSION ==========")
    print(conversions)
    print("Nombre de règles :", len(conversions))
