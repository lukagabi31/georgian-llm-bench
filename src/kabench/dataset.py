"""Loading and validation of benchmark items (bench/*.yaml)."""

from __future__ import annotations

import random
from pathlib import Path

import yaml

from .georgian import georgian_ratio, latin_ratio, normalize
from .types import Item

INSTRUCTIONS = {
    "mc": "უპასუხე მხოლოდ სწორი ვარიანტის ასოთი (ა, ბ, გ ან დ). ბოლო ხაზზე დაწერე: პასუხი: <ასო>",
    "exact": "ბოლო ხაზზე დაწერე მხოლოდ პასუხი ამ ფორმატით: პასუხი: <პასუხი>",
    "translation": "დააბრუნე მხოლოდ თარგმანი, ახსნის გარეშე.",
}
TRANSLATE = {"ka": "თარგმნე ქართულად:", "en": "თარგმნე ინგლისურად:"}


class DatasetError(ValueError):
    pass


def _arrange(item_id: str, position: int, options: list[str]) -> list[int]:
    """Option order for one item: the correct option (index 0) goes to slot position % 4, so the answer letters
    are balanced across a file, and the wrong options fill the other slots in a shuffled order. random.Random
    seeded with a string uses SHA-512, so the order is the same on every machine and Python version."""
    wrong = list(range(1, len(options)))
    random.Random(f"kabench:{item_id}").shuffle(wrong)
    wrong.insert(position % len(options), 0)
    return wrong


def _parse_item(raw: dict, defaults: dict, passages: dict[str, str], position: int = 0) -> Item:
    kind = raw.get("kind", defaults.get("kind"))
    category = defaults["category"]
    common = dict(
        id=raw["id"],
        category=category,
        kind=kind,
        subcategory=raw.get("subcategory", ""),
        target_lang=raw.get("target_lang", defaults.get("target_lang", "ka")),
        explanation=raw.get("explanation", ""),
        sources=list(raw.get("sources", [])),
        status=raw.get("status", defaults.get("status", "draft")),
    )
    if kind == "mc":
        options = [raw["correct"], raw["trap"], *raw["distractors"]]
        order = _arrange(raw["id"], position, options)
        shuffled = [options[i] for i in order]
        stem = raw["prompt"]
        if "passage" in raw:
            stem = f"წაიკითხე ტექსტი და უპასუხე კითხვას.\n\n{passages[raw['passage']].strip()}\n\nკითხვა: {stem}"
        body = "\n".join(f"{letter}) {text}" for letter, text in zip("აბგდ", shuffled, strict=False))
        return Item(
            prompt=f"{stem}\n\n{body}",
            options=shuffled,
            answer=order.index(0),
            trap_index=order.index(1),
            **common,
        )
    if kind == "exact":
        answers = raw["answers"] if isinstance(raw["answers"], list) else [raw["answers"]]
        return Item(prompt=raw["prompt"], answers=[str(a) for a in answers], trap=str(raw.get("trap", "")), **common)
    if kind == "translation":
        target = common["target_lang"]
        return Item(
            prompt=f"{TRANSLATE[target]}\n{raw['source']}",
            source=raw["source"],
            references=list(raw["references"]),
            **common,
        )
    raise DatasetError(f"{raw.get('id')}: unknown kind {kind!r}")


def load_file(path: Path) -> list[Item]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    defaults = {k: data[k] for k in ("category", "kind", "target_lang", "status") if k in data}
    if "category" not in defaults:
        raise DatasetError(f"{path}: missing top-level 'category'")
    passages = data.get("passages", {})
    return [_parse_item(raw, defaults, passages, i) for i, raw in enumerate(data["items"])]


def load(paths: list[Path] | Path) -> list[Item]:
    if isinstance(paths, Path | str):
        paths = [Path(paths)]
    files: list[Path] = []
    for p in map(Path, paths):
        files.extend(sorted(p.glob("*.yaml")) if p.is_dir() else [p])
    items = [item for f in files for item in load_file(f)]
    problems = validate(items)
    if problems:
        raise DatasetError("invalid dataset:\n  " + "\n  ".join(problems))
    return items


def validate(items: list[Item]) -> list[str]:
    """Structural checks. Returns a list of problems (empty when valid)."""
    problems: list[str] = []
    seen: set[str] = set()
    for it in items:
        where = f"{it.id} ({it.category})"
        if it.id in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(it.id)
        if it.status not in {"draft", "reviewed"}:
            problems.append(f"{where}: status must be draft or reviewed")
        if it.kind == "mc":
            if len(it.options) != 4:
                problems.append(f"{where}: needs exactly 4 options, got {len(it.options)}")
            if len({normalize(o) for o in it.options}) != len(it.options):
                problems.append(f"{where}: duplicate options")
            if it.answer == it.trap_index:
                problems.append(f"{where}: trap equals the answer")
        elif it.kind == "exact":
            if not it.answers or not all(a.strip() for a in it.answers):
                problems.append(f"{where}: no accepted answer")
            if it.trap and normalize(it.trap) in {normalize(a) for a in it.answers}:
                problems.append(f"{where}: trap is an accepted answer")
            for a in it.answers:
                if it.target_lang == "ka" and georgian_ratio(a) < 1.0:
                    problems.append(f"{where}: answer {a!r} is not in Georgian script")
                if it.target_lang == "en" and latin_ratio(a) < 1.0:
                    problems.append(f"{where}: answer {a!r} is not in Latin script")
        elif it.kind == "translation":
            if not it.references:
                problems.append(f"{where}: no reference translation")
            check = georgian_ratio if it.target_lang == "ka" else latin_ratio
            if any(check(r) < 1.0 for r in it.references):
                problems.append(f"{where}: reference not in the target script")
    return problems
