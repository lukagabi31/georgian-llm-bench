"""Georgian-language utilities: normalization, script detection, transliteration and number words.

The transliteration and number-word functions are used two ways: by the scorer, and by the test suite to check
that every numeral and transliteration item in the dataset has the right gold answer.
"""

from __future__ import annotations

import re
import unicodedata

MKHEDRULI = range(0x10D0, 0x1100)  # modern Georgian letters (incl. a few archaic ones)
MTAVRULI = range(0x1C90, 0x1CC0)  # Georgian "capital" forms, used for all-caps headings
ASOMTAVRULI = range(0x10A0, 0x10D0)
NUSKHURI = range(0x2D00, 0x2D30)

_QUOTES = "\"'„“”«»‚‘’`"


def is_georgian(ch: str) -> bool:
    cp = ord(ch)
    return cp in MKHEDRULI or cp in MTAVRULI or cp in ASOMTAVRULI or cp in NUSKHURI


def fold_mtavruli(text: str) -> str:
    """Map Mtavruli (U+1C90..) to the matching Mkhedruli letter (U+10D0..). Georgian has no letter case, but
    Mtavruli is used for all-caps text and some models emit it; it is the same letter."""
    return "".join(chr(ord(c) - 0x1C90 + 0x10D0) if ord(c) in MTAVRULI else c for c in text)


def georgian_ratio(text: str) -> float:
    """Share of letters in the text that are Georgian. 1.0 for empty or letter-less text."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 1.0
    return sum(is_georgian(c) for c in letters) / len(letters)


def latin_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 1.0
    return sum("a" <= c.lower() <= "z" for c in letters) / len(letters)


def normalize(text: str) -> str:
    """Normalization for exact-match scoring: NFC, Mtavruli folded, lowercase, quotes and trailing punctuation
    removed, whitespace collapsed. Hyphens are kept (ვაჟა-ფშაველა) but spaces around them are removed."""
    text = fold_mtavruli(unicodedata.normalize("NFC", text)).lower()
    text = text.strip().strip(_QUOTES).strip()
    text = re.sub(r"\s*-\s*", "-", text)
    text = re.sub(r"\s+", " ", text)
    return text.rstrip(".!?,;:").strip().strip(_QUOTES).strip()


# --------------------------------------------------------------------------- transliteration

# Georgian national romanization system (2002). No apostrophes: ejective and aspirated pairs merge (კ/ქ -> k).
NATIONAL = {
    "ა": "a", "ბ": "b", "გ": "g", "დ": "d", "ე": "e", "ვ": "v", "ზ": "z", "თ": "t", "ი": "i", "კ": "k",
    "ლ": "l", "მ": "m", "ნ": "n", "ო": "o", "პ": "p", "ჟ": "zh", "რ": "r", "ს": "s", "ტ": "t", "უ": "u",
    "ფ": "p", "ქ": "k", "ღ": "gh", "ყ": "q", "შ": "sh", "ჩ": "ch", "ც": "ts", "ძ": "dz", "წ": "ts", "ჭ": "ch",
    "ხ": "kh", "ჯ": "j", "ჰ": "h",
}  # fmt: skip


def romanize(text: str) -> str:
    """Transliterate Georgian text with the 2002 national system. Non-Georgian characters pass through."""
    return "".join(NATIONAL.get(c, c) for c in fold_mtavruli(text))


# --------------------------------------------------------------------------- numbers

_UNITS = [
    "ნული", "ერთი", "ორი", "სამი", "ოთხი", "ხუთი", "ექვსი", "შვიდი", "რვა", "ცხრა", "ათი",
    "თერთმეტი", "თორმეტი", "ცამეტი", "თოთხმეტი", "თხუთმეტი", "თექვსმეტი", "ჩვიდმეტი", "თვრამეტი", "ცხრამეტი",
]  # fmt: skip
_SCORES = {1: "ოც", 2: "ორმოც", 3: "სამოც", 4: "ოთხმოც"}  # 20, 40, 60, 80: Georgian counts in twenties
_HUNDREDS = {1: "ას", 2: "ორას", 3: "სამას", 4: "ოთხას", 5: "ხუთას", 6: "ექვსას", 7: "შვიდას", 8: "რვაას", 9: "ცხრაას"}


def number_to_words(n: int) -> str:
    """Spell a number from 0 to 999 999 in Georgian words.

    Georgian is vigesimal below 100: 37 = ოცდაჩვიდმეტი ("twenty and seventeen"), 50 = ორმოცდაათი ("two-twenty
    and ten"). A round stem takes -ი when nothing follows (ასი, ათასი) and drops it when something does
    (ას ოცი, ათას ერთი)."""
    if not 0 <= n < 1_000_000:
        raise ValueError("supported range is 0..999999")
    if n < 20:
        return _UNITS[n]
    if n < 100:
        score, rest = divmod(n, 20)
        return _SCORES[score] + ("ი" if rest == 0 else "და" + _UNITS[rest])
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        return _HUNDREDS[hundreds] + ("ი" if rest == 0 else " " + number_to_words(rest))
    thousands, rest = divmod(n, 1000)
    head = "ათას" if thousands == 1 else number_to_words(thousands) + " ათას"
    return head + ("ი" if rest == 0 else " " + number_to_words(rest))


_WORD_TO_NUMBER: dict[str, int] | None = None


def words_to_number(text: str) -> int | None:
    """Inverse of number_to_words for 0..9999 (lookup table, built once). None when not a number word."""
    global _WORD_TO_NUMBER
    if _WORD_TO_NUMBER is None:
        _WORD_TO_NUMBER = {number_to_words(i): i for i in range(0, 10_000)}
    return _WORD_TO_NUMBER.get(normalize(text))
