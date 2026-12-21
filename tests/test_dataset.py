from collections import Counter

from kabench.dataset import load, validate
from kabench.georgian import normalize
from kabench.types import Item

from .conftest import BENCH


def test_dataset_is_valid_and_complete(items):
    assert validate(items) == []
    cats = Counter(it.category for it in items)
    assert set(cats) == {"grammar", "morphology", "numerals", "transliteration", "translation", "reading", "culture"}
    assert all(n >= 13 for n in cats.values())


def test_option_order_is_deterministic(items):
    again = {it.id: it for it in load(BENCH)}
    for it in items:
        if it.kind == "mc":
            assert again[it.id].options == it.options


def test_answer_letters_are_balanced(items):
    letters = Counter(it.gold_letter for it in items if it.kind == "mc")
    assert max(letters.values()) - min(letters.values()) <= 3


def test_every_mc_item_has_a_distinct_trap(items):
    for it in items:
        if it.kind == "mc":
            assert it.trap_index != it.answer
            assert len({normalize(o) for o in it.options}) == 4


def test_culture_items_cite_sources_except_proverbs(items):
    for it in items:
        if it.category == "culture" and it.subcategory != "proverbs":
            assert it.sources, it.id


def test_reading_items_include_their_passage(by_id):
    assert "უშგულამდე" in by_id["RE-03"].prompt
    assert by_id["RE-03"].prompt.rstrip().endswith(by_id["RE-03"].options[-1])


def test_validate_catches_broken_items():
    bad = [
        Item(id="A", category="grammar", kind="mc", prompt="?", options=["x", "y", "z"], answer=0, trap_index=0),
        Item(id="A", category="morphology", kind="exact", prompt="?", answers=["წყლის"], trap="წყლის"),
        Item(id="B", category="translation", kind="translation", prompt="?", references=["hello"], target_lang="ka"),
    ]
    problems = "\n".join(validate(bad))
    for expected in ["exactly 4 options", "trap equals the answer", "duplicate id", "trap is an accepted answer",
                     "not in the target script"]:  # fmt: skip
        assert expected in problems
