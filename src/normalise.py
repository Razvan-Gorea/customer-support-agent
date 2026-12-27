"""Make customer details comparable for verification (policy ID-9).

An empty result means the detail is missing: never treat it as a match.
"""
import re
import unicodedata

# supported countries (ADDR-5): US/Canada, UK, Ireland
_COUNTRY_CODES = ("1", "44", "353")


def normalise_name(name: str) -> str:
    """Ignore case, accents and extra spaces."""
    folded = unicodedata.normalize("NFKD", unicodedata.normalize("NFKD", name).casefold())
    plain = "".join(c for c in folded if not unicodedata.combining(c))
    # phone keyboards insert a curly apostrophe automatically
    return " ".join(plain.replace("\u2019", "'").split())


def normalise_email(email: str) -> str:
    return email.strip().lower()


def normalise_phone(phone: str) -> str:
    """Digits only, without the country code or the leading trunk 0."""
    international = re.match(r"\D*(\+|00)", phone)
    digits = re.sub(r"[^0-9]", "", phone).removeprefix("00")
    # without + or 00, only a number too long to be national carries a country
    # code; this keeps US area codes like 442 and 353 intact
    if international or len(digits) > 10:
        for code in _COUNTRY_CODES:
            if digits.startswith(code):
                digits = digits.removeprefix(code)
                break
    return digits.removeprefix("0")
