"""Answer extraction and scoring."""

from __future__ import annotations

import random
import re
from collections import Counter

from .georgian import fold_mtavruli, georgian_ratio, latin_ratio, normalize
from .types import Item

# Latin letters map onto the same positions: a/A = ა, b/B = ბ, c/C or g/G = გ, d/D = დ.
_LETTER_INDEX = {"ა": 0, "ბ": 1, "გ": 2, "დ": 3, "a": 0, "b": 1, "c": 2, "g": 2, "d": 3}
_LABEL = re.compile(r"(?:პასუხი|სწორი პასუხი|answer|final answer)\s*(?:არის|is)?\s*[:：\-–]?\s*", re.I)
_TRANSLATION_LABEL = re.compile(r"^\s*(?:თარგმანი|translation|თარგმნილი ტექსტი)\s*[:：]\s*", re.I)

WRONG_SCRIPT_THRESHOLD = 0.5  # below this share of target-script letters the answer is in the wrong script


def _clean(text: str) -> str:
    text = fold_mtavruli(text)
    text = re.sub(r"[*_`#]+", "", text)  # markdown emphasis
    return text.strip()


def extract_choice(item: Item, response: str) -> int | None:
    """Return the chosen option index, or None when no single choice can be read."""
    text = _clean(response)
    labelled = list(_LABEL.finditer(text))
    if labelled:
        tail = text[labelled[-1].end() :]
        m = re.match(r"\(?\s*([აბგდa-dgA-DG])(?![ა-ჰa-z])", tail)
        if m:
            return _LETTER_INDEX[m.group(1).lower()]
    first = text.splitlines()[0].strip() if text else ""
    # A bare letter on the first line. Latin letters must be followed by ")", "." or ":" so that an English
    # sentence starting with "A" is not read as option ა.
    m = re.match(r"^\(?([აბგდ])(?:\)|\.|:|\s|$)", first) or re.match(r"^\(?([a-dgA-DG])(?:\)|\.|:|$)", first)
    if m:
        return _LETTER_INDEX[m.group(1).lower()]
    # The model answered with the option text instead of a letter.
    norm = normalize(text)
    hits = [i for i, opt in enumerate(item.options) if normalize(opt) == norm]
    return hits[0] if len(hits) == 1 else None


def extract_short(response: str) -> str | None:
    text = _clean(response)
    if not text:
        return None
    labelled = list(_LABEL.finditer(text))
    if labelled:
        return text[labelled[-1].end() :].splitlines()[0].strip() or None
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else None


def extract_translation(response: str) -> str:
    text = _clean(response)
    text = _TRANSLATION_LABEL.sub("", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return " ".join(lines).strip().strip("\"'„“”«»").strip()


# --------------------------------------------------------------------------- chrF


def _ngrams(text: str, n: int) -> Counter:
    return Counter(text[i : i + n] for i in range(len(text) - n + 1))


def chrf(hypothesis: str, reference: str, max_n: int = 6, beta: float = 2.0) -> float:
    """Character n-gram F-score (Popović 2015), 0..100, as computed by sacrebleu's chrF with default settings
    (n = 1..6, beta = 2, whitespace removed), except that both strings are lowercased and Mtavruli-folded.

    chrF works on characters, so it gives partial credit for a correct stem with a wrong ending. That matters
    for Georgian, where one word carries case, number and person suffixes and word-level BLEU is too harsh."""
    hyp = re.sub(r"\s+", "", fold_mtavruli(hypothesis).lower())
    ref = re.sub(r"\s+", "", fold_mtavruli(reference).lower())
    if not hyp or not ref:
        return 0.0
    precisions, recalls = [], []
    for n in range(1, max_n + 1):
        h, r = _ngrams(hyp, n), _ngrams(ref, n)
        if not h or not r:
            continue
        overlap = sum((h & r).values())
        precisions.append(overlap / sum(h.values()))
        recalls.append(overlap / sum(r.values()))
    if not precisions:
        return 0.0
    p, rc = sum(precisions) / len(precisions), sum(recalls) / len(recalls)
    if p == 0 and rc == 0:
        return 0.0
    b2 = beta * beta
    return 100 * (1 + b2) * p * rc / (b2 * p + rc)


# --------------------------------------------------------------------------- per-item scoring

TRANSLATION_PASS = 50.0  # chrF at or above this counts as an acceptable translation in pass-rate tables


def score(item: Item, response: str) -> tuple[str, float, bool, list[str]]:
    """Score one response. Returns (extracted answer, score 0..1, correct, flags)."""
    flags: list[str] = []
    if item.kind == "mc":
        choice = extract_choice(item, response)
        if choice is None:
            return "", 0.0, False, ["unparsed"]
        if choice == item.trap_index:
            flags.append("trap")
        ok = choice == item.answer
        return "აბგდ"[choice], float(ok), ok, flags

    if item.kind == "exact":
        answer = extract_short(response)
        if answer is None:
            return "", 0.0, False, ["unparsed"]
        ratio = georgian_ratio(answer) if item.target_lang == "ka" else latin_ratio(answer)
        if ratio < WRONG_SCRIPT_THRESHOLD:
            flags.append("wrong_script")
        got = normalize(answer)
        ok = got in {normalize(a) for a in item.answers}
        if not ok and item.trap and got == normalize(item.trap):
            flags.append("trap")
        return answer, float(ok), ok, flags

    if item.kind == "translation":
        hyp = extract_translation(response)
        if not hyp:
            return "", 0.0, False, ["unparsed"]
        ratio = georgian_ratio(hyp) if item.target_lang == "ka" else latin_ratio(hyp)
        if ratio < WRONG_SCRIPT_THRESHOLD:
            return hyp, 0.0, False, ["wrong_script"]
        if normalize(hyp) == normalize(item.source):
            flags.append("untranslated")
        best = max(chrf(hyp, ref) for ref in item.references)
        return hyp, best / 100, best >= TRANSLATION_PASS, flags

    raise ValueError(f"unknown kind {item.kind}")


def bootstrap_ci(values: list[float], iterations: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% percentile bootstrap interval of the mean. Seeded, so reports are reproducible."""
    if not values:
        return 0.0, 0.0
    if len(set(values)) == 1:
        return values[0], values[0]
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(iterations))
    return means[int(0.025 * iterations)], means[int(0.975 * iterations) - 1]
