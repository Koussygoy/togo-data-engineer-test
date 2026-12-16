
import sys
from pathlib import Path
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from profile_data import load_csv, DATA_DIR
from unit_conversion import convert_to_reference_unit


conversions = load_csv(DATA_DIR / "unites_conversion.csv")


def test_maize_sack_50kg_conversion():
    price, reference_unit = convert_to_reference_unit(
        Decimal("5000"), "Maïs", "sac 50 kg", conversions
    )

    assert price == Decimal("100")
    assert reference_unit == "kg"


def test_oil_bidon_20l_conversion():
    price, reference_unit = convert_to_reference_unit(
        Decimal("3000"), "Huile de palme", "bidon 20 l", conversions
    )

    assert price == Decimal("150")
    assert reference_unit == "l"


def test_gari_bol_conversion():
    price, reference_unit = convert_to_reference_unit(
        Decimal("1800"), "Gari", "bol", conversions
    )

    assert price is not None
    assert reference_unit == "kg"


def test_non_convertible_unit():
    price, reference_unit = convert_to_reference_unit(
        Decimal("1000"), "Maïs", "tas", conversions
    )

    assert price is None
    assert reference_unit is None


def test_missing_parameters():
    assert convert_to_reference_unit(
        None, "Maïs", "kg", conversions
    ) == (None, None)
