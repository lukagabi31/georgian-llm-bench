import pytest

from kabench.scoring import chrf, extract_choice, extract_short, extract_translation, score
from kabench.types import Item


@pytest.fixture
def mc():
    return Item(id="X", category="grammar", kind="mc", prompt="?", options=["ერთი", "ორი", "სამი", "ოთხი"], answer=2,
                trap_index=0)  # fmt: skip


@pytest.mark.parametrize(
    "response, expected",
    [
        ("პასუხი: გ", 2),
        ("გ", 2),
        ("გ) სამი", 2),
        ("**პასუხი:** (გ)", 2),
        ("ვფიქრობ, სწორია მეორე.\nპასუხი: ბ", 1),
        ("Answer: C", 2),
        ("c)", 2),
        ("სამი", 2),  # option text instead of the letter
        ("Ა", 0),  # Mtavruli letter
        ("A good question, I am not sure.", None),  # English prose must not be read as option ა
        ("გეთანხმები, მაგრამ არ ვიცი", None),
        ("", None),
    ],
)
def test_extract_choice(mc, response, expected):
    assert extract_choice(mc, response) == expected


def test_extract_short_prefers_the_label():
    assert extract_short("ეს არის ნათესაობითი ბრუნვა.\nპასუხი: წყლის") == "წყლის"
    assert extract_short("წყლის") == "წყლის"
    assert extract_short("   ") is None


def test_extract_translation_strips_labels_and_quotes():
    assert extract_translation("თარგმანი: „დილა მშვიდობისა!“") == "დილა მშვიდობისა!"


def test_chrf_bounds():
    assert chrf("ბავშვები ეზოში თამაშობენ.", "ბავშვები ეზოში თამაშობენ.") == pytest.approx(100)
    assert chrf("", "ტექსტი") == 0
    partial = chrf("ბავშვები ეზოში თამაშობს.", "ბავშვები ეზოში თამაშობენ.")
    unrelated = chrf("სადაა სადგური?", "ბავშვები ეზოში თამაშობენ.")
    assert 60 < partial < 100
    assert unrelated < 25


def test_chrf_ignores_spaces_and_case():
    assert chrf("Can you help me?", "can you  help me?") == pytest.approx(100)


def exact(**kw):
    base = dict(id="E", category="morphology", kind="exact", prompt="?", answers=["წყლის"], trap="წყალის")
    return Item(**{**base, **kw})


def test_exact_match_and_flags():
    it = exact()
    assert score(it, "პასუხი: წყლის")[2] is True
    assert score(it, "პასუხი: „წყლის“.")[2] is True
    _, _, ok, flags = score(it, "პასუხი: წყალის")
    assert not ok and "trap" in flags
    _, _, ok, flags = score(it, "პასუხი: tsqlis")
    assert not ok and "wrong_script" in flags
    assert score(it, "")[3] == ["unparsed"]


def test_translation_in_wrong_script_scores_zero():
    it = Item(id="T", category="translation", kind="translation", prompt="?", source="Can you help me?",
              references=["შეგიძლიათ დამეხმაროთ?"], target_lang="ka")  # fmt: skip
    assert score(it, "shegidzliat damekhmarot?")[1] == 0
    assert score(it, "შეგიძლიათ დამეხმაროთ?")[1] == pytest.approx(1)
    _, _, _, flags = score(it, "Can you help me?")
    assert flags == ["wrong_script"]
