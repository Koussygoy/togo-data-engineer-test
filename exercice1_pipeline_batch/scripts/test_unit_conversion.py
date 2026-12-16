
from decimal import Decimal

from profile_data import load_csv, DATA_DIR
from unit_conversion import convert_to_reference_unit


conversions = load_csv(DATA_DIR / "unites_conversion.csv")

tests = [
    (Decimal("5000"), "Maïs", "sac 50 kg"),
    (Decimal("2000"), "Maïs", "bol"),
    (Decimal("1800"), "Gari", "bol"),
    (Decimal("3000"), "Huile de palme", "bidon 20 l"),
    (Decimal("1000"), "Maïs", "tas"),
]

print("\n========== TEST CONVERSION DES UNITES ==========")

for price, product, unit in tests:
    result, reference_unit = convert_to_reference_unit(
        price,
        product,
        unit,
        conversions
    )

    print(
        f"{product:18} | {unit:12} | "
        f"{price} XOF -> {result} XOF/{reference_unit}"
    )
