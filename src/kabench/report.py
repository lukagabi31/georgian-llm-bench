"""Markdown, HTML and JSON reports."""

from __future__ import annotations

import html
import json
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .runner import CATEGORY_ORDER
from .types import Item, ModelSummary

CATEGORY_LABELS = {
    "grammar": "Grammar (გრამატიკა)",
    "morphology": "Morphology (ბრუნება)",
    "numerals": "Numerals (რიცხვები)",
    "transliteration": "Transliteration (ტრანსლიტერაცია)",
    "translation": "Translation, chrF (თარგმანი)",
    "reading": "Reading (წაკითხულის გააზრება)",
    "culture": "Culture (კულტურა)",
}


def _pct(x: float) -> str:
    return f"{100 * x:.0f}"


def dataset_summary(items: list[Item]) -> dict:
    cats = Counter(it.category for it in items)
    letters = Counter(it.gold_letter for it in items if it.kind == "mc")
    return {
        "items": len(items),
        "categories": {c: cats[c] for c in sorted(cats, key=lambda c: CATEGORY_ORDER.index(c))},
        "mc_answer_letters": {k: letters[k] for k in "აბგდ"},
        "reviewed": sum(it.status == "reviewed" for it in items),
    }


def to_markdown(summaries: list[ModelSummary], items: list[Item], failures_per_model: int = 8) -> str:
    cats = [c for c in CATEGORY_ORDER if any(c in s.categories for s in summaries)]
    ds = dataset_summary(items)
    by_id = {it.id: it for it in items}
    out = ["# kabench report", ""]
    out.append(
        f"{ds['items']} items in {len(ds['categories'])} categories · generated "
        f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · "
        f"native-speaker reviewed: {ds['reviewed']}/{ds['items']}"
    )
    out += ["", "## Leaderboard", "", "Scores are 0–100. Overall is the unweighted mean of the category scores.", ""]
    out.append("| Model | Overall | " + " | ".join(c.capitalize() for c in cats) + " |")
    out.append("|---|---:|" + "---:|" * len(cats))
    for s in sorted(summaries, key=lambda s: -s.overall):
        row = [s.model, f"**{_pct(s.overall)}**"]
        row += [_pct(s.categories[c].score) if c in s.categories else "–" for c in cats]
        out.append("| " + " | ".join(row) + " |")

    out += ["", "## By category (95% bootstrap interval)", ""]
    for c in cats:
        out += [f"### {CATEGORY_LABELS.get(c, c)}", "", "| Model | Score | 95% CI | Flags |", "|---|---:|---|---|"]
        for s in sorted(summaries, key=lambda s: -s.categories[c].score if c in s.categories else 1):
            cs = s.categories.get(c)
            if not cs:
                continue
            flags = ", ".join(f"{k} {v}" for k, v in sorted(cs.flags.items())) or "–"
            out.append(f"| {s.model} | {_pct(cs.score)} | {_pct(cs.ci_low)}–{_pct(cs.ci_high)} | {flags} |")
        out.append("")

    out += ["## Hardest items", "", "Items most models got wrong.", ""]
    wrong = Counter(r.item_id for s in summaries for r in s.results if not r.correct)
    out += ["| Item | Category | Wrong | Prompt |", "|---|---|---:|---|"]
    for item_id, n in wrong.most_common(10):
        it = by_id[item_id]
        first = it.prompt.splitlines()[0][:80].replace("|", "\\|")
        out.append(f"| {item_id} | {it.category}/{it.subcategory} | {n}/{len(summaries)} | {first} |")

    out += ["", "## Failures", ""]
    for s in summaries:
        fails = [r for r in s.results if not r.correct][:failures_per_model]
        if not fails:
            continue
        out += [f"### {s.model}", ""]
        for r in fails:
            it = by_id[r.item_id]
            gold = it.options[it.answer] if it.kind == "mc" else (it.answers[0] if it.answers else it.references[0])
            got = r.extracted or r.response.strip()[:120] or "(empty)"
            flags = f" · {', '.join(r.flags)}" if r.flags else ""
            out.append(f"- **{r.item_id}** ({r.category}/{r.subcategory}){flags}: expected `{gold}`, got `{got}`")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def to_html(markdown: str) -> str:
    """A minimal standalone HTML page: tables rendered, everything else as paragraphs."""
    body: list[str] = []
    rows: list[str] = []

    def flush() -> None:
        if rows:
            body.append("<table>" + "".join(rows) + "</table>")
            rows.clear()

    for line in markdown.splitlines():
        if line.startswith("|"):
            cells = [html.escape(c.strip()).replace("**", "") for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            tag = "th" if not rows else "td"
            rows.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>")
            continue
        flush()
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            body.append(f"<h{level}>{html.escape(line.lstrip('# '))}</h{level}>")
        elif line.startswith("- "):
            body.append(f"<p>• {html.escape(line[2:]).replace('**', '')}</p>")
        elif line.strip():
            body.append(f"<p>{html.escape(line)}</p>")
    flush()
    style = (
        "body{font-family:system-ui,'Noto Sans Georgian',sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem}"
        "table{border-collapse:collapse;margin:1rem 0}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}"
        "th{background:#f4f4f4}"
    )
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><title>kabench report</title><style>{style}</style><body>{"".join(body)}</body></html>\n'  # noqa: E501


def to_json(summaries: list[ModelSummary], items: list[Item]) -> str:
    return json.dumps(
        {"dataset": dataset_summary(items), "models": [asdict(s) for s in summaries]}, ensure_ascii=False, indent=2
    )


def write(summaries: list[ModelSummary], items: list[Item], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = to_markdown(summaries, items)
    (out_dir / "report.md").write_text(md, encoding="utf-8")
    (out_dir / "report.html").write_text(to_html(md), encoding="utf-8")
    (out_dir / "results.json").write_text(to_json(summaries, items), encoding="utf-8")
    return out_dir / "report.md"
