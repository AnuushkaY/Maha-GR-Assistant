"""
Deterministic Devanagari formatting helpers for Phase 4 (Draft GR
translation).

These helpers NEVER call an LLM. Financial amounts, dates, official
reference numbers, and numerals should always be transformed using
deterministic Python logic rather than AI generation.

This module is intentionally independent of FastAPI, Gemini, and the
rest of the project so that every function can be unit-tested.
"""

from datetime import date, datetime


# ============================================================
# Western → Devanagari Digit Translation
# ============================================================

_WESTERN_TO_DEVANAGARI = str.maketrans(
    "0123456789",
    "०१२३४५६७८९"
)


def to_devanagari_digits(text: str) -> str:
    """
    Converts all Western digits inside a string into
    Devanagari digits.

    Examples
    --------
    "12345"
        -> "१२३४५"

    "AI Lab 2026"
        -> "AI Lab २०२६"
    """

    if text is None:
        return ""

    return str(text).translate(_WESTERN_TO_DEVANAGARI)


# ============================================================
# Indian Number Formatting
# ============================================================

def format_indian_number(number) -> str:
    """
    Formats an integer using the Indian numbering system.

    Examples
    --------
    100
        -> "100"

    1200
        -> "1,200"

    125000
        -> "1,25,000"

    40000000
        -> "4,00,00,000"
    """

    try:
        number = int(round(float(number)))
    except (TypeError, ValueError):
        return str(number)

    negative = number < 0
    number = abs(number)

    digits = str(number)

    if len(digits) <= 3:
        formatted = digits

    else:

        last_three = digits[-3:]
        remaining = digits[:-3]

        groups = []

        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        if remaining:
            groups.insert(0, remaining)

        formatted = ",".join(groups) + "," + last_three

    if negative:
        formatted = "-" + formatted

    return formatted


# ============================================================
# Currency Formatting
# ============================================================

def format_amount_marathi(amount) -> str:
    """
    Formats a currency amount using:

    • Indian comma grouping
    • Rupee symbol
    • Devanagari numerals

    Examples
    --------
    40000000
        -> ₹४,००,००,०००

    2500000
        -> ₹२५,००,०००
    """

    if amount in ("", None):
        return ""

    grouped = format_indian_number(amount)

    return "₹" + to_devanagari_digits(grouped)


# ============================================================
# Marathi Month Names
# ============================================================

_MARATHI_MONTHS = {

    1: "जानेवारी",
    2: "फेब्रुवारी",
    3: "मार्च",
    4: "एप्रिल",
    5: "मे",
    6: "जून",
    7: "जुलै",
    8: "ऑगस्ट",
    9: "सप्टेंबर",
    10: "ऑक्टोबर",
    11: "नोव्हेंबर",
    12: "डिसेंबर"

}


# ============================================================
# Date Formatting
# ============================================================

def format_date_marathi(date_value) -> str:
    """
    Converts dates into official Marathi format.

    Supported Inputs
    ----------------
    datetime.date

    datetime.datetime

    YYYY-MM-DD

    DD/MM/YYYY

    Examples
    --------
    "2026-07-26"

        ->

    "२६ जुलै, २०२६"
    """

    if not date_value:
        return ""

    day = None
    month = None
    year = None

    # ---------------------------------------
    # datetime/date object
    # ---------------------------------------

    if isinstance(date_value, (date, datetime)):

        day = date_value.day
        month = date_value.month
        year = date_value.year

    else:

        text = str(date_value).strip()

        # YYYY-MM-DD

        if (
            len(text) == 10
            and text[4] == "-"
            and text[7] == "-"
        ):

            y, m, d = text.split("-")

            if (
                y.isdigit()
                and m.isdigit()
                and d.isdigit()
            ):

                year = int(y)
                month = int(m)
                day = int(d)

        # DD/MM/YYYY

        elif "/" in text:

            pieces = text.split("/")

            if (
                len(pieces) == 3
                and all(piece.isdigit() for piece in pieces)
            ):

                day = int(pieces[0])
                month = int(pieces[1])
                year = int(pieces[2])

    # Parsing failed

    if (
        day is None
        or month not in _MARATHI_MONTHS
        or year is None
    ):
        return str(date_value)

    return (
        f"{to_devanagari_digits(day)} "
        f"{_MARATHI_MONTHS[month]}, "
        f"{to_devanagari_digits(year)}"
    )


# ============================================================
# Government Resolution Reference Code
# ============================================================

def format_gr_reference_code(code: str) -> str:
    """
    Government Resolution reference numbers are official
    identifiers and should NEVER be translated or reformatted.

    Example
    -------
    GR-0526/PRA-61/14-A

    remains

    GR-0526/PRA-61/14-A
    """

    if code is None:
        return ""

    return str(code)


# ============================================================
# Local Test
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("Testing devanagari_utils.py")
    print("=" * 60)

    print()

    print("Digit Conversion")
    print("----------------")
    print(to_devanagari_digits("2026"))
    print(to_devanagari_digits("AI Lab 2026"))

    print()

    print("Indian Number Formatting")
    print("------------------------")
    print(format_indian_number(100))
    print(format_indian_number(1200))
    print(format_indian_number(125000))
    print(format_indian_number(40000000))

    print()

    print("Amount Formatting")
    print("-----------------")
    print(format_amount_marathi(40000000))
    print(format_amount_marathi(2500000))

    print()

    print("Date Formatting")
    print("---------------")
    print(format_date_marathi("2026-07-26"))
    print(format_date_marathi("26/07/2026"))
    print(format_date_marathi(date(2026, 7, 26)))

    print()

    print("Reference Code")
    print("--------------")
    print(format_gr_reference_code("GR-0526/PRA-61/14-A"))

    print()

    # --------------------------------------------------------
    # Assertions
    # --------------------------------------------------------

    assert format_amount_marathi(40000000) == "₹४,००,००,०००"

    assert format_amount_marathi(25000000) == "₹२,५०,००,०००"

    assert format_date_marathi("2026-07-26") == "२६ जुलै, २०२६"

    assert (
        format_gr_reference_code("GR-0526/PRA-61/14-A")
        == "GR-0526/PRA-61/14-A"
    )

    print("All tests passed successfully.")