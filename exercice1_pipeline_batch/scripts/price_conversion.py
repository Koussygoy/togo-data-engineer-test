
import re
from decimal import Decimal, InvalidOperation


EUR_TO_XOF = Decimal("655.957")


def is_missing(value):
    if value is None:
        return True

    text = str(value).strip().lower()

    return text in ("", "nan", "none", "null")


def parse_price(value):
    if is_missing(value):
        return None

    text = str(value).strip()

    text = re.sub(
        r"(?i)\s*(FCFA|F\s*CFA|XOF|EUR)\s*$",
        "",
        text
    )

    text = text.replace(" ", "")

    try:
        price = Decimal(text)

    except InvalidOperation:
        return None

    if not price.is_finite() or price <= 0:
        return None

    return price


def normalize_currency(value):
    # Une devise absente est consideree comme XOF
    if is_missing(value):
        return "XOF"

    currency = str(value).strip().upper()
    currency = currency.replace(" ", "")

    if currency in ("FCFA", "XOF"):
        return "XOF"

    if currency == "EUR":
        return "EUR"

    return None


def convert_to_xof(price, currency):
    if price is None or currency is None:
        return None

    if currency == "XOF":
        return price

    if currency == "EUR":
        return price * EUR_TO_XOF

    return None
