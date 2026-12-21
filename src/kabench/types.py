from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["mc", "exact", "translation"]
LETTERS = ["ა", "ბ", "გ", "დ"]  # Georgian lists are labelled with the first letters of the alphabet


@dataclass
class Item:
    id: str
    category: str
    kind: Kind
    prompt: str
    subcategory: str = ""
    # mc
    options: list[str] = field(default_factory=list)
    answer: int = -1  # index of the correct option
    trap_index: int = -1  # index of the most tempting wrong option
    # exact
    answers: list[str] = field(default_factory=list)  # accepted answers, first is canonical
    trap: str = ""  # the most likely wrong answer (what a model without the skill would write)
    # translation
    source: str = ""
    references: list[str] = field(default_factory=list)
    # shared
    target_lang: str = "ka"  # language/script the answer must be in
    explanation: str = ""
    sources: list[str] = field(default_factory=list)
    status: str = "draft"  # draft -> reviewed (native-speaker check)

    @property
    def gold_letter(self) -> str:
        return LETTERS[self.answer] if self.kind == "mc" else ""


@dataclass
class ItemResult:
    item_id: str
    category: str
    subcategory: str
    model: str
    response: str
    extracted: str
    score: float  # 0..1 (chrF/100 for translation)
    correct: bool
    flags: list[str] = field(default_factory=list)  # unparsed, wrong_script, trap, error


@dataclass
class CategorySummary:
    category: str
    n: int
    score: float
    ci_low: float
    ci_high: float
    flags: dict[str, int] = field(default_factory=dict)


@dataclass
class ModelSummary:
    model: str
    overall: float
    categories: dict[str, CategorySummary]
    subcategories: dict[str, float]
    results: list[ItemResult]
