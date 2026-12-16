
from profile_data import load_csv, DATA_DIR
from normalization import (
    normalize_product,
    normalize_unit,
    normalize_market
)

# Chargement du référentiel des marchés
marches = load_csv(DATA_DIR / "marches_ref.csv")

reference_codes = marches["code_marche"].dropna().tolist()


# ==================================================
# TEST DES PRODUITS
# ==================================================

print("\n========== TEST DES PRODUITS ==========")

products = [
    "Maïs blanc",
    "Petit mil",
    "tomate fraiche",
    "Riz importe",
    "Ignames",
    "Soja",
    "Tomate",
]

for product in products:
    print(f"{product:20} -> {normalize_product(product)}")


# ==================================================
# TEST DES UNITES
# ==================================================

print("\n========== TEST DES UNITES ==========")

units = [
    "kg",
    "KG",
    "sac100kg",
    "sac50kg",
    "bol",
    "tas",
    "panier",
]

for unit in units:
    print(f"{unit:20} -> {normalize_unit(unit)}")


# ==================================================
# TEST DES MARCHES
# ==================================================

print("\n========== TEST DES MARCHES ==========")

markets = [
    "KAR05",
    "CEN02",
    "LOM03",
    "KAR-01",
    "KAR-12",
    "XXX-99",
    "TOGO",
]

for market in markets:
    print(
        f"{market:20} -> "
        f"{normalize_market(market, reference_codes)}"
    )
