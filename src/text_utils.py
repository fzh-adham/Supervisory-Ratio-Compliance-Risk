import re


def normalize_digits(value: str) -> str:
    translation = str.maketrans(
        {
            "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
            "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
            "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
            "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
            "٫": ".", "،": ",",
        }
    )
    return str(value).translate(translation)


def normalize_name(value: str) -> str:
    value = normalize_digits(value)
    value = str(value).lower()

    replacements = {
        "ي": "ی",
        "ك": "ک",
        "ة": "ه",
        "ؤ": "و",
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "‌": " ",
        "\u200c": " ",
    }

    for old, new in replacements.items():
        value = value.replace(old, new)

    value = re.sub(r"[\u064B-\u065F\u0670]", "", value)
    value = re.sub(r"[^0-9a-zA-Z\u0600-\u06FF]+", " ", value)

    return re.sub(r"\s+", " ", value).strip()


def normalize_compact(value: str) -> str:
    return normalize_name(value).replace(" ", "")


def split_sentences(text: str) -> list[str]:
    text = normalize_digits(text)
    # Do not split decimals such as 12.5.
    parts = re.split(r"(?<!\d)[.!?](?!\d)|[؛;؟]+|\n+", text.strip())
    return [re.sub(r"\s+", " ", part).strip() for part in parts if part.strip()]
