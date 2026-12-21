"""Command-line interface: kabench items | validate | run | export."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .dataset import DatasetError, load
from .providers import MOCK_PROFILES, ProviderError, ResponseCache, get_provider
from .report import dataset_summary, write
from .runner import CATEGORY_ORDER, build_prompt, run_model

DEFAULT_BENCH = Path("bench")
DEFAULT_MODELS = [f"mock:{p}" for p in MOCK_PROFILES]


def _load(args) -> list:
    items = load([Path(p) for p in args.bench])
    if getattr(args, "categories", None):
        items = [it for it in items if it.category in args.categories]
    if getattr(args, "limit", None):
        per: Counter = Counter()
        kept = []
        for it in items:
            if per[it.category] < args.limit:
                kept.append(it)
                per[it.category] += 1
        items = kept
    return items


def cmd_items(args) -> int:
    items = _load(args)
    ds = dataset_summary(items)
    print(f"{ds['items']} items, native-speaker reviewed: {ds['reviewed']}")
    for cat, n in ds["categories"].items():
        subs = Counter(it.subcategory for it in items if it.category == cat)
        print(f"  {cat:<16}{n:>4}   " + ", ".join(f"{s} {c}" for s, c in sorted(subs.items())))
    print("  mc answer letters: " + " ".join(f"{k}={v}" for k, v in ds["mc_answer_letters"].items()))
    if args.show:
        for it in items:
            if it.id == args.show:
                print("\n" + build_prompt(it))
    return 0


def cmd_validate(args) -> int:
    items = _load(args)  # load() raises on any problem
    print(f"OK: {len(items)} items are valid")
    return 0


def cmd_export(args) -> int:
    """Export items to CSV for review in a spreadsheet: one row per item with the gold answer."""
    items = _load(args)
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "subcategory", "status", "prompt", "gold", "trap", "explanation", "ok?", "note"])
        for it in items:
            if it.kind == "mc":
                gold, trap = f"{it.gold_letter}) {it.options[it.answer]}", it.options[it.trap_index]
            elif it.kind == "exact":
                gold, trap = " | ".join(it.answers), it.trap
            else:
                gold, trap = " | ".join(it.references), ""
            w.writerow([it.id, it.category, it.subcategory, it.status, it.prompt, gold, trap, it.explanation, "", ""])
    print(f"wrote {len(items)} items to {args.out}")
    return 0


def cmd_run(args) -> int:
    items = _load(args)
    models = args.models or DEFAULT_MODELS
    providers = [get_provider(m) for m in models]
    cache = None if args.no_cache else ResponseCache(Path(args.cache))
    summaries = []
    for p in providers:
        tty = sys.stderr.isatty()

        def progress(i: int, n: int, name: str = p.name, tty: bool = tty) -> None:
            if tty:
                print(f"\r{name}: {i}/{n}", end="" if i < n else "\n", file=sys.stderr)

        summaries.append(run_model(p, items, cache, progress))

    cats = [c for c in CATEGORY_ORDER if any(c in s.categories for s in summaries)]
    width = max(len(s.model) for s in summaries) + 2
    print(f"{'model':<{width}}{'overall':>8}" + "".join(f"{c[:7]:>9}" for c in cats))
    for s in sorted(summaries, key=lambda s: -s.overall):
        line = f"{s.model:<{width}}{100 * s.overall:>8.1f}"
        line += "".join(f"{100 * s.categories[c].score:>9.1f}" if c in s.categories else f"{'-':>9}" for c in cats)
        print(line)
    errors = sum("error" in r.flags for s in summaries for r in s.results)
    if errors:
        print(f"warning: {errors} requests failed; see results.json", file=sys.stderr)
    if args.out:
        path = write(summaries, items, Path(args.out))
        print(f"report: {path}")

    if args.gate:
        target = next((s for s in summaries if s.model == args.gate), None)
        if target is None:
            print(f"gate model {args.gate!r} was not run", file=sys.stderr)
            return 2
        if args.min_score is not None and target.overall < args.min_score:
            print(f"GATE FAILED: {target.model} overall {target.overall:.3f} < {args.min_score}", file=sys.stderr)
            return 1
        if args.max_score is not None and target.overall > args.max_score:
            print(f"GATE FAILED: {target.model} overall {target.overall:.3f} > {args.max_score}", file=sys.stderr)
            return 1
        print(f"gate passed: {target.model} overall {target.overall:.3f}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="kabench", description="A Georgian-language benchmark for LLMs.")
    p.add_argument("--version", action="version", version=f"kabench {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--bench", nargs="+", default=[str(DEFAULT_BENCH)], help="item files or directories")
        sp.add_argument("--categories", nargs="+", choices=CATEGORY_ORDER, help="only these categories")
        sp.add_argument("--limit", type=int, help="at most N items per category (quick smoke runs)")

    sp = sub.add_parser("items", help="list the dataset")
    common(sp)
    sp.add_argument("--show", metavar="ID", help="print the full prompt of one item")
    sp.set_defaults(func=cmd_items)

    sp = sub.add_parser("validate", help="check every item file")
    common(sp)
    sp.set_defaults(func=cmd_validate)

    sp = sub.add_parser("export", help="export items to CSV for native-speaker review")
    common(sp)
    sp.add_argument("--out", default="review.csv")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("run", help="run models and write a report")
    common(sp)
    sp.add_argument("--models", nargs="+", help="vendor:model specs (default: the four mock models)")
    sp.add_argument("--out", help="directory for report.md, report.html and results.json")
    sp.add_argument("--cache", default=".cache/responses.jsonl", help="response cache for real models")
    sp.add_argument("--no-cache", action="store_true")
    sp.add_argument("--gate", metavar="MODEL", help="fail (exit 1) if this model's overall score is out of bounds")
    sp.add_argument("--min-score", type=float)
    sp.add_argument("--max-score", type=float)
    sp.set_defaults(func=cmd_run)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (DatasetError, ProviderError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
