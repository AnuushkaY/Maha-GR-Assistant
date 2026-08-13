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
    Converts all Western digits inside a string into Devanagari digits.
    """
    if text is None:
        return ""
    return str(text).translate(_WESTERN_TO_DEVANAGARI)


_DEVANAGARI_TO_WESTERN = str.maketrans("०१२३४५६७८९", "0123456789")


def to_western_digits(text: str) -> str:
    """
    Converts all Devanagari digits inside a string into Western digits.
    """
    if text is None:
        return ""
    return str(text).translate(_DEVANAGARI_TO_WESTERN)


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


_ENGLISH_MONTHS = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December"
}


# ============================================================
# Date Formatting
# ============================================================

def format_date_marathi(date_value) -> str:
    """Converts dates into official Marathi format (e.g. '२६ जुलै, २०२६')."""
    if not date_value:
        return ""

    day, month, year = _parse_date_components(date_value)
    if day is None or month not in _MARATHI_MONTHS or year is None:
        return str(date_value)

    return f"{to_devanagari_digits(day)} {_MARATHI_MONTHS[month]}, {to_devanagari_digits(year)}"


def format_date_english(date_value) -> str:
    """Converts dates into official English format (e.g. '26 July 2026')."""
    if not date_value:
        return ""

    day, month, year = _parse_date_components(date_value)
    if day is None or month not in _ENGLISH_MONTHS or year is None:
        return str(date_value)

    return f"{day} {_ENGLISH_MONTHS[month]} {year}"


def _parse_date_components(date_value):
    if isinstance(date_value, (date, datetime)):
        return date_value.day, date_value.month, date_value.year

    text = str(date_value).strip()
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        y, m, d = text.split("-")
        if y.isdigit() and m.isdigit() and d.isdigit():
            return int(d), int(m), int(y)
    elif "/" in text:
        pieces = text.split("/")
        if len(pieces) == 3 and all(p.isdigit() for p in pieces):
            return int(pieces[0]), int(pieces[1]), int(pieces[2])

    return None, None, None


# ============================================================
# Government Resolution Reference Code
# ============================================================

def format_gr_reference_code(code: str) -> str:
    """
    Government Resolution reference numbers are official
    identifiers and should NEVER be translated or reformatted.
    """
    if code is None:
        return ""
    return str(code)


# ============================================================
# Official Department Lookup
# ============================================================

DEPARTMENT_LOOKUP = {
    "higher and technical education": {
        "en": "Higher and Technical Education Department",
        "mr": "उच्च व तंत्र शिक्षण विभाग"
    },
    "higher & technical education": {
        "en": "Higher and Technical Education Department",
        "mr": "उच्च व तंत्र शिक्षण विभाग"
    },
    "higher and technical education department": {
        "en": "Higher and Technical Education Department",
        "mr": "उच्च व तंत्र शिक्षण विभाग"
    },
    "उच्च व तंत्र शिक्षण विभाग": {
        "en": "Higher and Technical Education Department",
        "mr": "उच्च व तंत्र शिक्षण विभाग"
    },
    "rural development": {
        "en": "Rural Development Department",
        "mr": "ग्राम विकास विभाग"
    },
    "ग्राम विकास विभाग": {
        "en": "Rural Development Department",
        "mr": "ग्राम विकास विभाग"
    },
    "finance": {
        "en": "Finance Department",
        "mr": "वित्त विभाग"
    },
    "वित्त विभाग": {
        "en": "Finance Department",
        "mr": "वित्त विभाग"
    },
    "revenue": {
        "en": "Revenue and Forest Department",
        "mr": "महसूल व वन विभाग"
    },
    "revenue and forest": {
        "en": "Revenue and Forest Department",
        "mr": "महसूल व वन विभाग"
    },
    "महसूल व वन विभाग": {
        "en": "Revenue and Forest Department",
        "mr": "महसूल व वन विभाग"
    },
    "health": {
        "en": "Public Health Department",
        "mr": "सार्वजनिक आरोग्य विभाग"
    },
    "public health": {
        "en": "Public Health Department",
        "mr": "सार्वजनिक आरोग्य विभाग"
    },
    "सार्वजनिक आरोग्य विभाग": {
        "en": "Public Health Department",
        "mr": "सार्वजनिक आरोग्य विभाग"
    },
    "agriculture": {
        "en": "Agriculture, Animal Husbandry, Dairy Development and Fisheries Department",
        "mr": "कृषी, पशुसंवर्धन, दुग्धव्यवसाय विकास व मत्स्यव्यवसाय विभाग"
    },
    "कृषी, पशुसंवर्धन, दुग्धव्यवसाय विकास व मत्स्यव्यवसाय विभाग": {
        "en": "Agriculture, Animal Husbandry, Dairy Development and Fisheries Department",
        "mr": "कृषी, पशुसंवर्धन, दुग्धव्यवसाय विकास व मत्स्यव्यवसाय विभाग"
    },
    "school education": {
        "en": "School Education and Sports Department",
        "mr": "शालेय शिक्षण व क्रीडा विभाग"
    },
    "शालेय शिक्षण व क्रीडा विभाग": {
        "en": "School Education and Sports Department",
        "mr": "शालेय शिक्षण व क्रीडा विभाग"
    },
    "law and judiciary": {
        "en": "Law and Judiciary Department",
        "mr": "विधी व न्याय विभाग"
    },
    "विधी व न्याय विभाग": {
        "en": "Law and Judiciary Department",
        "mr": "विधी व न्याय विभाग"
    },
    "water resources": {
        "en": "Water Resources Department",
        "mr": "जलसंपदा विभाग"
    },
    "जलसंपदा विभाग": {
        "en": "Water Resources Department",
        "mr": "जलसंपदा विभाग"
    },
    "industries": {
        "en": "Industries, Energy and Labour Department",
        "mr": "उद्योग, ऊर्जा व कामगार विभाग"
    },
    "उद्योग, ऊर्जा व कामगार विभाग": {
        "en": "Industries, Energy and Labour Department",
        "mr": "उद्योग, ऊर्जा व कामगार विभाग"
    },
    "urban development": {
        "en": "Urban Development Department",
        "mr": "नगर विकास विभाग"
    },
    "नगर विकास विभाग": {
        "en": "Urban Development Department",
        "mr": "नगर विकास विभाग"
    },
    "food, civil supplies and consumer protection": {
        "en": "Food, Civil Supplies and Consumer Protection Department",
        "mr": "अन्न, नागरी पुरवठा व ग्राहक संरक्षण विभाग"
    },
    "अन्न, नागरी पुरवठा व ग्राहक संरक्षण विभाग": {
        "en": "Food, Civil Supplies and Consumer Protection Department",
        "mr": "अन्न, नागरी पुरवठा व ग्राहक संरक्षण विभाग"
    },
    "general administration": {
        "en": "General Administration Department",
        "mr": "सामान्य प्रशासन विभाग"
    },
    "सामान्य प्रशासन विभाग": {
        "en": "General Administration Department",
        "mr": "सामान्य प्रशासन विभाग"
    }
}


def get_official_department_name(dept_name: str, language: str = "English") -> str:
    """
    Looks up the official Maharashtra Government Department name in the
    target language ("English" or "Marathi"). Never concatenates duplicate suffix.
    """
    if not dept_name:
        return "General Administration Department" if language == "English" else "सामान्य प्रशासन विभाग"

    clean_key = dept_name.strip().lower()
    lang_code = "mr" if str(language).strip().lower() in ("mr", "marathi", "मराठी") else "en"

    # Search exact match
    if clean_key in DEPARTMENT_LOOKUP:
        return DEPARTMENT_LOOKUP[clean_key][lang_code]

    # Partial match search
    for key, value in DEPARTMENT_LOOKUP.items():
        if key in clean_key or clean_key in key:
            return value[lang_code]

    # Fallback if unknown department
    if lang_code == "mr":
        return f"{dept_name} विभाग" if not dept_name.endswith("विभाग") else dept_name
    else:
        # Strip Devanagari 'विभाग' if present
        clean_dept = dept_name.replace("विभाग", "").strip()
        return f"{clean_dept} Department" if not clean_dept.lower().endswith("department") else clean_dept


# ============================================================
# Deterministic Amount in Words
# ============================================================

_EN_UNITS = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
             "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
_EN_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

_MR_UNITS = {
    0: "", 1: "एक", 2: "दोन", 3: "तीन", 4: "चार", 5: "पाच", 6: "सहा", 7: "सात", 8: "आठ", 9: "ऊऊ",
    10: "दहा", 11: "अकरा", 12: "बारा", 13: "तेरा", 14: "चौदा", 15: "पंधरा", 16: "सोळा", 17: "सतरा",
    18: "अठरा", 19: "एकोणीस", 20: "वीस", 21: "एकवीस", 22: "बावीस", 23: "तेवीस", 24: "चौवीस",
    25: "पंचवीस", 26: "सव्वीस", 27: "सत्तावीस", 28: "अठ्ठावीस", 29: "एकोणतीस", 30: "तीस",
    31: "एकतीस", 32: "बत्तीस", 33: "तेत्तीस", 34: "चौत्तीस", 35: "तीस", 36: "छत्तीस",
    37: "सदतीस", 38: "अडतीस", 39: "एकोणचाळीस", 40: "चाळीस", 41: "एकचाळीस", 42: "बेचाळीस",
    43: "त्रेशेचाळीस", 44: "चौचाळीस", 45: "पंचेचाळीस", 46: "शेचाळीस", 47: "सत्ताचाळीस",
    48: "अष्ठेचाळीस", 49: "एकोणपन्नास", 50: "पन्नास", 51: "एकपन्नास", 52: "बावन्न",
    53: "त्रेपन्न", 54: "चौपन्न", 55: "पन्न", 56: "छप्पन्न", 57: "सत्तावन्न", 58: "अठ्ठावन्न",
    59: "एकोणसाठ", 60: "साठ", 61: "एकसाठ", 62: "बासाठ", 63: "त्रेसाठ", 64: "चौसाठ", 65: "पासष्ठ",
    66: "सहासाठ", 67: "सदुसष्ठ", 68: "अडसष्ठ", 69: "एकोणसत्तर", 70: "सत्तर", 71: "एकस्तर",
    72: "बाहत्तर", 73: "त्र्याहत्तर", 74: "चौऱ्याहत्तर", 75: "पंचाहत्तर", 76: "शहात्तर",
    77: "सत्त्याहत्तर", 78: "अठ्ठ्याहत्तर", 79: "एकोणऐंशी", 80: "ऐंशी", 81: "एकऐंशी",
    82: "ब्याऐंशी", 83: "त्र्याऐंशी", 84: "चौऱ्याऐंशी", 85: "पंचाऐंशी", 86: "शहाऐंशी",
    87: "सत्त्याऐंशी", 88: "अठ्ठ्याऐंशी", 89: "एकोणनव्वद", 90: "नव्वद", 91: "एकान्वद",
    92: "ब्यान्वद", 93: "त्र्यान्वद", 94: "चौऱ्यान्वद", 95: "पंचान्वद", 96: "शहान्वद",
    97: "सत्त्यान्वद", 98: "अठ्ठ्यान्वद", 99: "एकोणशे"
}


def _en_under_thousand(n: int) -> str:
    if n == 0:
        return ""
    if n < 20:
        return _EN_UNITS[n]
    if n < 100:
        rem = _EN_UNITS[n % 10]
        return _EN_TENS[n // 10] + (" " + rem if rem else "")
    rem = _en_under_thousand(n % 100)
    return _EN_UNITS[n // 100] + " Hundred" + (" " + rem if rem else "")


def _mr_under_thousand(n: int) -> str:
    if n == 0:
        return ""
    if n < 100:
        return _MR_UNITS.get(n, str(n))
    rem = _mr_under_thousand(n % 100)
    hundred_part = _MR_UNITS.get(n // 100, str(n // 100)) + " शे"
    return hundred_part + (" " + rem if rem else "")


def generate_amount_in_words(amount, language: str = "English") -> str:
    """
    Deterministically generates amount in words for Indian numbering.
    Supports English ("Fifty Lakh Rupees Only") and Marathi ("पन्नास लाख रुपये फक्त").
    """
    if amount in (None, ""):
        return ""

    try:
        num = int(round(float(amount)))
    except (ValueError, TypeError):
        return str(amount)

    if num == 0:
        return "Zero Rupees Only" if language.lower() == "english" else "शून्य रुपये फक्त"

    is_marathi = str(language).strip().lower() in ("mr", "marathi", "मराठी")

    crore = num // 10000000
    num %= 10000000

    lakh = num // 100000
    num %= 100000

    thousand = num // 1000
    num %= 1000

    remainder = num

    if is_marathi:
        parts = []
        if crore > 0:
            parts.append(f"{_mr_under_thousand(crore)} कोटी")
        if lakh > 0:
            parts.append(f"{_mr_under_thousand(lakh)} लाख")
        if thousand > 0:
            parts.append(f"{_mr_under_thousand(thousand)} हजार")
        if remainder > 0:
            parts.append(_mr_under_thousand(remainder))

        words = " ".join(parts).strip()
        return f"{words} रुपये फक्त"
    else:
        parts = []
        if crore > 0:
            parts.append(f"{_en_under_thousand(crore)} Crore")
        if lakh > 0:
            parts.append(f"{_en_under_thousand(lakh)} Lakh")
        if thousand > 0:
            parts.append(f"{_en_under_thousand(thousand)} Thousand")
        if remainder > 0:
            parts.append(_en_under_thousand(remainder))

        words = " ".join(parts).strip()
        return f"{words} Rupees Only"


# ============================================================
# Officer Name Transliteration Helper
# ============================================================

_COMMON_NAMES_TRANSLITERATION = {
    "rajesh kumar": "राजेश कुमार",
    "sunil sharma": "सुनील शर्मा",
    "amit shah": "अमित शाह",
    "priya deshmukh": "प्रिया देशमुख",
    "sanjay patil": "संजय पाटील",
    "anita joshi": "अनिता जोशी",
    "vijay kadam": "विजय कदम",
    "prakash mehta": "प्रकाश मेहता",
    "vinod vishwanath chaudhari": "विनोद विश्वनाथ चौधरी",
    "sandeep chimanrao londhe": "संदीप चिमणराव लोंढे",
    "dilip v. jagtap": "दिलीप व. जगताप",
}


def transliterate_officer_name(name: str, language: str = "English") -> str:
    """
    Transliterates officer name deterministically if available, or returns name.
    """
    if not name:
        return ""

    is_marathi = str(language).strip().lower() in ("mr", "marathi", "मराठी")
    if not is_marathi:
        return name

    clean = name.strip().lower()
    if clean in _COMMON_NAMES_TRANSLITERATION:
        return _COMMON_NAMES_TRANSLITERATION[clean]

    return name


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