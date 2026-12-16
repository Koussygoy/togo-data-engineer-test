
from profile_data import load_csv, DATA_DIR

def main():
    print("\n========== REFERENTIEL DES MARCHES ==========")
    markets = load_csv(DATA_DIR / "marches_ref.csv")
    print(markets.to_string(index=False))
    print("\nColonnes :", list(markets.columns))
    print("Nombre de marchés :", len(markets))

    print("\n========== REFERENTIEL DES UNITES ==========")
    units = load_csv(DATA_DIR / "unites_conversion.csv")
    print(units.to_string(index=False))
    print("\nColonnes :", list(units.columns))
    print("Nombre de conversions :", len(units))


if __name__ == "__main__":
    main()
