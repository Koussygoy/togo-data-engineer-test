
from decimal import Decimal

from price_conversion import (
    parse_price,
    normalize_currency,
    convert_to_xof
)


# ==================================================
# TEST 1 : EXTRACTION DU PRIX
# ==================================================

print("\n========== TEST EXTRACTION DU PRIX ==========")

price_tests = [
    "35560",
    "35560 FCFA",
    "595 FCFA",
    "1480",
    "-1480",
    "",
    None,
    "abc",
]

for value in price_tests:
    print(f"{str(value):20} -> {parse_price(value)}")


# ==================================================
# TEST 2 : NORMALISATION DES DEVISES
# ==================================================

print("\n========== TEST NORMALISATION DEVISE ==========")

currency_tests = [
    "XOF",
    "FCFA",
    "F CFA",
    "EUR",
    "",
    None,
    "USD",
]

for value in currency_tests:
    print(f"{str(value):20} -> {normalize_currency(value)}")


# ==================================================
# TEST 3 : CONVERSION EN XOF
# ==================================================

print("\n========== TEST CONVERSION EN XOF ==========")

conversion_tests = [
    (Decimal("5000"), "XOF"),
    (Decimal("10"), "EUR"),
    (Decimal("250"), "XOF"),
    (None, "XOF"),
    (Decimal("500"), None),
]

for price, currency in conversion_tests:
    result = convert_to_xof(price, currency)
    print(f"{price} {currency} -> {result}")
