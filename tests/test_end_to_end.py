import csv
import json

import pytest

from kabench.cli import main
from kabench.providers import MockProvider, ProviderError, ResponseCache, get_provider
from kabench.runner import run_model

from .conftest import BENCH


def test_reference_model_scores_100_and_trap_model_scores_0(items):
    """The gold answers and the scorer agree, and every trap is actually scored as wrong."""
    ref = run_model(MockProvider("reference"), items)
    trap = run_model(MockProvider("trap"), items)
    assert ref.overall == pytest.approx(1.0)
    assert all(r.correct for r in ref.results)
    assert trap.overall == pytest.approx(0.0)


def test_latin_model_fails_only_where_georgian_script_is_required(items):
    s = run_model(MockProvider("latin"), items)
    assert s.categories["grammar"].score == 1.0  # letters are fine
    assert s.categories["morphology"].score == 0.0  # Georgian answers in Latin letters
    assert s.categories["morphology"].flags["wrong_script"] == 24
    assert s.subcategories["translation/ka-en"] == pytest.approx(1.0)
    assert s.subcategories["translation/en-ka"] == 0.0


def test_random_model_is_near_chance_on_multiple_choice(items):
    mc = [it for it in items if it.kind == "mc"]
    s = run_model(MockProvider("random", seed=1), mc)
    acc = sum(r.correct for r in s.results) / len(s.results)
    assert 0.1 < acc < 0.4


def test_cli_run_writes_reports_and_gate(tmp_path, capsys):
    out = tmp_path / "rep"
    assert main(["run", "--bench", str(BENCH), "--out", str(out), "--gate", "mock:reference", "--min-score", "1"]) == 0
    md = (out / "report.md").read_text(encoding="utf-8")
    assert "## Leaderboard" in md and "mock:trap" in md and "## Hardest items" in md
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert data["dataset"]["items"] == 139
    assert "<table>" in (out / "report.html").read_text(encoding="utf-8")
    assert main(["run", "--bench", str(BENCH), "--models", "mock:latin", "--gate", "mock:latin", "--min-score",
                 "0.9"]) == 1  # fmt: skip


def test_cli_limit_and_categories(capsys):
    assert main(["run", "--bench", str(BENCH), "--models", "mock:reference", "--categories", "numerals", "--limit",
                 "3"]) == 0  # fmt: skip
    out = capsys.readouterr().out
    assert "numeral" in out and "grammar" not in out


def test_export_review_csv(tmp_path):
    path = tmp_path / "review.csv"
    assert main(["export", "--bench", str(BENCH), "--out", str(path)]) == 0
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    assert len(rows) == 139 and rows[0]["gold"]


def test_provider_specs():
    assert get_provider("mock:reference").name == "mock:reference"
    assert get_provider("ollama:llama3.1").name == "ollama:llama3.1"
    with pytest.raises(ProviderError):
        get_provider("nope")
    with pytest.raises(ProviderError):
        get_provider("acme:model")
    with pytest.raises(ProviderError):
        get_provider("mock:unknown")


def test_missing_api_key_is_reported_per_item_not_crash(items, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = run_model(get_provider("openai:gpt-4o-mini"), items[:3])
    assert all(r.flags == ["error"] for r in s.results)


def test_response_cache_round_trip(tmp_path):
    cache = ResponseCache(tmp_path / "c.jsonl")
    key = ResponseCache.key("m", "s", "u")
    cache.put(key, "პასუხი: ა")
    assert ResponseCache(tmp_path / "c.jsonl").get(key) == "პასუხი: ა"
