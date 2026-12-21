import re

import pytest

from kabench.georgian import (
    fold_mtavruli,
    georgian_ratio,
    normalize,
    number_to_words,
    romanize,
    words_to_number,
)


@pytest.mark.parametrize(
    "n, words",
    [
        (0, "ნული"),
        (11, "თერთმეტი"),
        (20, "ოცი"),
        (30, "ოცდაათი"),
        (37, "ოცდაჩვიდმეტი"),
        (50, "ორმოცდაათი"),
        (99, "ოთხმოცდაცხრამეტი"),
        (100, "ასი"),
        (101, "ას ერთი"),
        (200, "ორასი"),
        (1000, "ათასი"),
        (1001, "ათას ერთი"),
        (2000, "ორი ათასი"),
        (2026, "ორი ათას ოცდაექვსი"),
        (300_000, "სამასი ათასი"),
    ],
)
def test_number_to_words(n, words):
    assert number_to_words(n) == words


def test_number_words_round_trip():
    for n in range(0, 10_000, 7):
        assert words_to_number(number_to_words(n)) == n
    assert words_to_number("not a number") is None


def test_numeral_items_match_the_generator(items):
    """Every Georgian number word in the dataset agrees with number_to_words."""
    checked = 0
    for it in items:
        if it.category != "numerals":
            continue
        digits = re.search(r"რიცხვი (\d+)", it.prompt)
        if digits:  # digits -> words
            assert normalize(it.answers[0]) == number_to_words(int(digits.group(1))), it.id
        else:  # words -> digits
            words = re.search(r"„(.+?)“", it.prompt).group(1)
            assert words_to_number(words) == int(it.answers[0]), it.id
        assert normalize(it.trap) != normalize(it.answers[0]), it.id
        checked += 1
    assert checked == 20


def test_romanization_items_match_the_national_system(items):
    for it in items:
        if it.subcategory == "to-latin":
            source = it.prompt.split(":")[-1].strip()
            assert romanize(source) == it.answers[0], it.id
        if it.subcategory == "to-georgian":
            latin = it.prompt.split(":")[-1].strip().lower()
            assert romanize(it.answers[0]) == latin, it.id


def test_national_system_has_no_apostrophes():
    assert romanize("წყალტუბო") == "tsqaltubo"
    assert romanize("ჭიათურა") == "chiatura"
    assert romanize("მცხეთა") == "mtskheta"


def test_mtavruli_is_folded_to_mkhedruli():
    assert fold_mtavruli("ᲗᲑᲘᲚᲘᲡᲘ") == "თბილისი"
    assert normalize("„ᲡᲝᲤᲚᲘᲡ“.") == "სოფლის"


def test_georgian_ratio():
    assert georgian_ratio("გამარჯობა") == 1.0
    assert georgian_ratio("gamarjoba") == 0.0
    assert georgian_ratio("123 !") == 1.0
