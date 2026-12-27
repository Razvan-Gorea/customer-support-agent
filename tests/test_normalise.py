import pytest

from src.normalise import normalise_email, normalise_name, normalise_phone


@pytest.mark.parametrize(
    "given, stored",
    [
        ("  JANE  ", "Jane"),
        ("Mary   Ann", "mary ann"),
        ("Jose", "José"),
        ("Jose\u0301", "José"),  # combining accent vs precomposed
        ("Zoe", "Zoë"),
        ("O\u2019Brien", "O'Brien"),  # curly apostrophe from phone keyboards
    ],
)
def test_names_that_match(given, stored):
    assert normalise_name(given) == normalise_name(stored)


@pytest.mark.parametrize(
    "a, b",
    [("Jane", "June"), ("Smith-Jones", "Smith Jones"), ("O'Brien", "OBrien"), ("Иван", "Олег")],
)
def test_names_that_differ(a, b):
    assert normalise_name(a) != normalise_name(b)


def test_email_ignores_case_and_surrounding_space():
    assert normalise_email("  Jane.Doe@Example.COM ") == "jane.doe@example.com"


@pytest.mark.parametrize(
    "other", ["janedoe@example.com", "jane.doe+shop@example.com", "jané.doe@example.com"]
)
def test_emails_that_differ(other):
    assert normalise_email(other) != normalise_email("jane.doe@example.com")


@pytest.mark.parametrize(
    "numbers",
    [
        # US / Canada
        ["+1 (555) 123-4567", "1-555-123-4567", "555.123.4567", "(555) 123 4567"],
        # UK
        ["+44 7911 123456", "+44 (0)7911 123456", "0044 7911 123456", "07911 123456"],
        # Irish mobile and Dublin landline
        ["+353 87 123 4567", "00353 87 123 4567", "087 123 4567"],
        ["+353 1 234 5678", "01 234 5678"],
        # short enough that only the + or 00 shows there is a country code
        ["+353 45 12345", "(+353) 45 12345", "00353 45 12345", "045 12345"],
        # US area codes that look like UK / Irish country codes
        ["442 555 1234", "+1 442 555 1234"],
        ["353 555 1234", "+1 353 555 1234"],
    ],
)
def test_phone_formats_of_one_number_match(numbers):
    assert len({normalise_phone(n) for n in numbers}) == 1


@pytest.mark.parametrize(
    "a, b",
    [("555 123 4567", "555 123 4568"), ("07911 123456", "07911 123457")],
)
def test_phones_that_differ(a, b):
    assert normalise_phone(a) != normalise_phone(b)


@pytest.mark.parametrize("junk", ["", "   ", "n/a", "+"])
def test_phone_without_digits_is_empty(junk):
    # callers must treat "" as a missing detail, never as a match
    assert normalise_phone(junk) == ""
