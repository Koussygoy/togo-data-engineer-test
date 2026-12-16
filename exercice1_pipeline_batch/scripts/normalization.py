
import re
import unicodedata


# ==========================================================
# 1. OUTIL DE NORMALISATION GENERALE
# ==========================================================

def clean_text(value):
    """Nettoie les espaces et uniformise la casse."""

    if value is None:
        return ""

    value = str(value).strip()
    value = unicodedata.normalize("NFC", value)

    value = re.sub(r"\s+", " ", value)

    return value.casefold()


# ==========================================================
# 2. NORMALISATION DES PRODUITS
# ==========================================================

PRODUCT_ALIASES = {
    "maïs": "Maïs",
    "mais": "Maïs",
    "maïs blanc": "Maïs",

    "riz importé": "Riz importé",
    "riz importe": "Riz importé",

    "riz local": "Riz local",

    "sorgho": "Sorgho",

    "mil": "Mil",
    "petit mil": "Mil",

    "haricot (niébé)": "Haricot (niébé)",
    "haricot niébé": "Haricot (niébé)",
    "niébé": "Haricot (niébé)",
    "niebe": "Haricot (niébé)",

    "gari": "Gari",
    "gari blanc": "Gari",

    "igname": "Igname",
    "ignames": "Igname",

    "huile de palme": "Huile de palme",
    "huile palme": "Huile de palme",

    "tomate fraîche": "Tomate fraîche",
    "tomate fraiche": "Tomate fraîche",
}


def normalize_product(value):
    """Retourne le nom canonique ou None si non reconnu."""

    product = clean_text(value)

    return PRODUCT_ALIASES.get(product)


# ==========================================================
# 3. NORMALISATION DES UNITES
# ==========================================================

UNIT_ALIASES = {
    "kg": "kg",

    "bol": "bol",

    "sac 50 kg": "sac 50 kg",
    "sac50kg": "sac 50 kg",

    "sac 100 kg": "sac 100 kg",
    "sac100kg": "sac 100 kg",

    "litre": "litre",

    "bidon 20 l": "bidon 20 l",
}


def normalize_unit(value):
    """Retourne l'unité canonique ou None si non reconnue."""

    unit = clean_text(value)

    return UNIT_ALIASES.get(unit)


# ==========================================================
# 4. NORMALISATION DES CODES MARCHES
# ==========================================================

def normalize_market(value, reference_codes):
    """
    Corrige les variations de format uniquement
    si le code correspond à un marché du référentiel.
    """

    if value is None:
        return None

    code = str(value).strip().upper()

    # Suppression des espaces et tirets pour comparaison
    compact_code = re.sub(r"[-\s]", "", code)

    for reference_code in reference_codes:
        reference_code = str(reference_code).strip().upper()

        reference_compact = re.sub(
            r"[-\s]", "", reference_code
        )

        if compact_code == reference_compact:
            return reference_code

    return None
