
from decimal import Decimal, InvalidOperation


def convert_to_reference_unit(price_xof, product, unit, conversions):
    """
    Convertit un prix en XOF vers son prix par unité de référence.

    Retourne :
        (prix_normalise, unite_reference)

    Si aucune conversion n'existe :
        (None, None)
    """

    if price_xof is None or product is None or unit is None:
        return None, None

    # Recherche prioritaire d'une conversion propre au produit
    specific = conversions[
        (conversions["produit"].astype(str).str.strip() == product)
        & (conversions["unite"].astype(str).str.strip() == unit)
    ]

    # Si aucune conversion spécifique n'existe,
    # rechercher une conversion générale (*)
    if specific.empty:
        specific = conversions[
            (conversions["produit"].astype(str).str.strip() == "*")
            & (conversions["unite"].astype(str).str.strip() == unit)
        ]

    if specific.empty:
        return None, None

    conversion = specific.iloc[0]

    try:
        quantity = Decimal(str(conversion["quantite_equivalente"]))
        reference_unit = str(conversion["unite_reference"]).strip()

        if quantity <= 0:
            return None, None

        normalized_price = price_xof / quantity

        return normalized_price, reference_unit

    except (InvalidOperation, ValueError, TypeError):
        return None, None
