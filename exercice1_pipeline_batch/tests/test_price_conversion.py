
import sys
from pathlib import Path
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from price_conversion import (
    parse_price,
    normalize_currency,
    convert_to_xof,
)


def test_parse_valid_prices():
    assert parse_price("35560") == Decimal("35560")
    assert parse_price("35560 FCFA") == Decimal("35560")
    assert parse_price("595 XOF") == Decimal("595")


def test_reject_invalid_prices():
    assert parse_price("-1480") is None
    assert parse_price("0") is None
    assert parse_price("") is None
    assert parse_price(None) is None
    assert parse_price("abc") is None


def test_normalize_currencies():
    assert normalize_currency("XOF") == "XOF"
    assert normalize_currency("FCFA") == "XOF"
    assert normalize_currency("F CFA") == "XOF"
    assert normalize_currency("EUR") == "EUR"


def test_missing_currency_defaults_to_xof():
    assert normalize_currency(None) == "XOF"
    assert normalize_currency("") == "XOF"


def test_reject_unsupported_currency():
    assert normalize_currency("USD") is None


def test_convert_xof():
    assert convert_to_xof(Decimal("5000"), "XOF") == Decimal("5000")


def test_convert_eur_to_xof():
    expected = Decimal("6559.570")
    assert convert_to_xof(Decimal("10"), "EUR") == expected


def test_reject_invalid_conversion():
    assert convert_to_xof(None, "XOF") is None
    assert convert_to_xof(Decimal("500"), None) is None
