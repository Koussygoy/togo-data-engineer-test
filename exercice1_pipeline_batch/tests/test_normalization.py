
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from normalization import normalize_product, normalize_unit, normalize_market


def test_normalize_product_aliases():
    assert normalize_product("Maïs blanc") == "Maïs"
    assert normalize_product("Petit mil") == "Mil"
    assert normalize_product("Riz importe") == "Riz importé"
    assert normalize_product("Ignames") == "Igname"
    assert normalize_product("Tomate fraiche") == "Tomate fraîche"


def test_reject_unknown_products():
    assert normalize_product("Soja") is None
    assert normalize_product("Tomate") is None
    assert normalize_product(None) is None


def test_normalize_units():
    assert normalize_unit("KG") == "kg"
    assert normalize_unit("sac50kg") == "sac 50 kg"
    assert normalize_unit("sac100kg") == "sac 100 kg"
    assert normalize_unit("bol") == "bol"


def test_reject_unknown_units():
    assert normalize_unit("tas") is None
    assert normalize_unit("panier") is None


def test_normalize_market_codes():
    references = ["KAR-05", "CEN-02", "LOM-03"]

    assert normalize_market("KAR05", references) == "KAR-05"
    assert normalize_market("cen02", references) == "CEN-02"
    assert normalize_market("LOM-03", references) == "LOM-03"


def test_reject_unknown_market_codes():
    references = ["KAR-05", "CEN-02", "LOM-03"]

    assert normalize_market("KAR-12", references) is None
    assert normalize_market("XXX-99", references) is None
    assert normalize_market(None, references) is None
