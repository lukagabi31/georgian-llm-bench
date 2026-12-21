"""Runs every item against every model and aggregates the scores."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable

from .dataset import INSTRUCTIONS
from .providers import SYSTEM_PROMPT, Provider, ProviderError, ResponseCache
from .scoring import bootstrap_ci, score
from .types import CategorySummary, Item, ItemResult, ModelSummary

CATEGORY_ORDER = ["grammar", "morphology", "numerals", "transliteration", "translation", "reading", "culture"]


def build_prompt(item: Item) -> str:
    return f"{item.prompt}\n\n{INSTRUCTIONS[item.kind]}"


def run_model(
    provider: Provider,
    items: list[Item],
    cache: ResponseCache | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> ModelSummary:
    results: list[ItemResult] = []
    is_mock = provider.name.startswith("mock:")
    for i, item in enumerate(items, 1):
        user = build_prompt(item)
        key = ResponseCache.key(provider.name, SYSTEM_PROMPT, user)
        cached = cache.get(key) if cache and not is_mock else None
        error = None
        if cached is not None:
            response = cached
        else:
            try:
                response = provider.complete(SYSTEM_PROMPT, user, item)
                if cache and not is_mock:
                    cache.put(key, response)
            except ProviderError as e:
                response, error = "", str(e)
        extracted, value, correct, flags = score(item, response)
        if error:
            flags = ["error"]
        results.append(
            ItemResult(
                item.id, item.category, item.subcategory, provider.name, response, extracted, value, correct, flags
            )
        )
        if progress:
            progress(i, len(items))
    return summarize(provider.name, results)


def summarize(model: str, results: list[ItemResult]) -> ModelSummary:
    by_cat: dict[str, list[ItemResult]] = defaultdict(list)
    by_sub: dict[str, list[float]] = defaultdict(list)
    for r in results:
        by_cat[r.category].append(r)
        by_sub[f"{r.category}/{r.subcategory or '-'}"].append(r.score)
    cats: dict[str, CategorySummary] = {}
    for cat in sorted(by_cat, key=lambda c: (CATEGORY_ORDER.index(c) if c in CATEGORY_ORDER else 99, c)):
        values = [r.score for r in by_cat[cat]]
        low, high = bootstrap_ci(values)
        flags = Counter(f for r in by_cat[cat] for f in r.flags)
        cats[cat] = CategorySummary(cat, len(values), sum(values) / len(values), low, high, dict(flags))
    # Macro average: every skill counts the same, however many items it has.
    overall = sum(c.score for c in cats.values()) / len(cats) if cats else 0.0
    subs = {k: sum(v) / len(v) for k, v in sorted(by_sub.items())}
    return ModelSummary(model, overall, cats, subs, results)
