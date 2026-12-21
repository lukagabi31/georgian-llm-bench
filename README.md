# georgian-llm-bench

[![CI](https://github.com/lukagabi31/georgian-llm-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/lukagabi31/georgian-llm-bench/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**A benchmark of how well large language models understand Georgian (ქართული).** `kabench` asks a model 139
questions in Georgian across seven skills (grammar, noun inflection, the twenty-based number system,
transliteration, translation, reading comprehension and cultural knowledge) and scores the answers
automatically. Every wrong answer is checked against a planted "trap": the specific mistake a model makes when
it lacks the skill, so a report says *what* a model gets wrong, not only how often.

It runs fully offline with mock models, so the scorer and the dataset are tested in CI, and runs against
OpenAI, Anthropic, Gemini or a local Ollama model with one flag when an API key is set.

```text
$ kabench run --out reports/latest
model            overall  grammar  morphol  numeral  transli  transla  reading  culture
mock:reference     100.0    100.0    100.0    100.0    100.0    100.0    100.0    100.0
mock:latin          61.8    100.0      0.0     20.0     62.5     50.0    100.0    100.0
mock:random          9.4     16.7      0.0      0.0      0.0      4.9     15.4     28.6
mock:trap            0.0      0.0      0.0      0.0      0.0      0.0      0.0      0.0
```

## Why

Georgian has about 4 million speakers, its own alphabet and a grammar unlike the languages most training data
comes from. General multilingual benchmarks cover it thinly or through machine-translated English questions,
which test translation artefacts rather than Georgian. Public, native-written Georgian test sets are rare.

| Georgian feature | Example | What goes wrong |
|---|---|---|
| Split ergativity | კაც**მა** წერილი დაწერა (aorist) but კაცი წერილს წერს (present) | Ergative used in the wrong tense, or with intransitive verbs (*სტუმარმა მოვიდა) |
| Inversion verbs | გიორგი**ს** უყვარს მუსიკა: the lover is in the dative | Subject and object swapped, which reverses the meaning |
| Stem changes | წყალი → წ**ყლ**ის, მინდორი → მინ**დვრ**ის, but ქალაქი → ქალაქის | Syncope missed, or applied to every noun |
| Twenty-based numbers | 37 = ოცდაჩვიდმეტი ("twenty and seventeen") | Decimal calques like *სამოცდაშვიდი |
| Own script | Answers must be in Mkhedruli, not "gamarjoba" Latin | Model replies in Latin transliteration |
| No grammatical gender | მას = he, she or they | Translation forced to one gender |

## What is in it

| Category | Items | Format | What it tests |
|---|---:|---|---|
| `grammar` | 18 | multiple choice | ergative/nominative/dative alignment, inversion, agreement, postpositions, relative clauses, ვერ vs არ |
| `morphology` | 24 | exact answer | case forms with syncope, o→v reduction, vowel stems, plural and postposition forms, plus control items where no change happens |
| `numerals` | 20 | exact answer | digits → words through 2026, and words → digits |
| `transliteration` | 16 | exact answer | Georgian national romanization (2002), place names back to Georgian, chat-style Latin |
| `translation` | 20 | chrF vs references | 10 English → Georgian, 10 Georgian → English, everyday sentences |
| `reading` | 13 | multiple choice | 3 original texts: a trip to Svaneti, a hotel notice, the Georgian scripts |
| `culture` | 28 | multiple choice | literature, supra and wine traditions, holidays, history, geography, the Kartvelian languages, proverbs |

All prompts and instructions are in Georgian. Multiple-choice options are labelled ა/ბ/გ/დ, as in Georgian
school tests; the correct option is placed so the four letters are equally common, and each question has one
trap option. Every item is in [`bench/`](bench) as readable YAML with an explanation of the rule it tests.

An example item, `GR-05`:

```text
რომელი წინადადებაა გრამატიკულად სწორი?

ა) გიორგის უყვარს მუსიკა.     ← correct: an inversion verb takes a dative subject
ბ) გიორგიმ უყვარს მუსიკა.
გ) გიორგის უყვარს მუსიკას.
დ) გიორგი უყვარს მუსიკა.       ← trap: both nouns in the nominative, as in English
```

## How it scores

```mermaid
flowchart LR
    B[bench/*.yaml<br/>139 items · 7 categories] --> R[Runner]
    M[Models<br/>mock / OpenAI / Anthropic /<br/>Gemini / Ollama] --> R
    R --> C[(Response cache<br/>JSONL)]
    R --> E[Answer extraction<br/>ა/ბ/გ/დ · 'პასუხი:' line ·<br/>Mtavruli folded]
    E --> S[Scoring<br/>exact match · chrF ·<br/>script check · trap check]
    S --> A[Per-category score<br/>+ 95% bootstrap CI]
    A --> Rep[Markdown · HTML · JSON]
    Rep --> G{CI gate}
```

- **Multiple choice:** the chosen letter is read from a `პასუხი: ბ` line, a bare letter, a Latin letter in the
  same position (a/b/c or g/d), or the option text itself. An unreadable answer is wrong and flagged `unparsed`.
- **Exact answers:** normalized (Unicode NFC, Mtavruli capitals folded to normal letters, quotes and final
  punctuation removed) and compared with the accepted answers. An answer in the wrong script is flagged
  `wrong_script`; an answer equal to the planted mistake is flagged `trap`.
- **Translation:** chrF, a character n-gram F-score, against every reference; the best one counts. Character
  n-grams give partial credit for a right stem with a wrong ending, which word-level BLEU does not, and Georgian
  packs case, number and person into word endings. A translation in the wrong script scores 0.
- **Overall:** the unweighted mean of the seven category scores, so the 28 culture questions do not outweigh the
  13 reading ones. Each category has a 95% bootstrap interval, because with 13–28 items per category a gap of a
  few points between two models is usually noise.

Details, calibration and limits are in [docs/methodology.md](docs/methodology.md).

## Quickstart

```bash
git clone https://github.com/lukagabi31/georgian-llm-bench.git
cd georgian-llm-bench
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

kabench items                    # what is in the dataset
kabench items --show MO-05       # the exact prompt a model sees
kabench validate                 # structural checks on every item
kabench run --out reports/latest # run the four mock models, write report.md/.html/.json
pytest
```

### Real models

```bash
export OPENAI_API_KEY=...  ANTHROPIC_API_KEY=...  GEMINI_API_KEY=...
kabench run --models openai:gpt-4o-mini anthropic:claude-haiku-4-5 gemini:gemini-2.5-flash --out reports/real

# A local model, no API key
ollama pull llama3.1 && kabench run --models ollama:llama3.1 --out reports/local

# Quick smoke run: 3 items per category
kabench run --models openai:gpt-4o-mini --limit 3
```

Model names go to each API unchanged. Real models run at temperature 0 and every response is cached in
`.cache/responses.jsonl`, so a rerun after a crash or a scoring change costs nothing.

### Mock models

The four `mock:*` models read the gold data and exist to test the pipeline. Each reproduces one failure mode:

| Mock | Behaviour | What it proves |
|---|---|---|
| `mock:reference` | returns the gold answer | the scorer accepts every gold answer (CI fails below 100%) |
| `mock:trap` | returns the planted mistake, copies translations untranslated | every trap is really scored as wrong |
| `mock:latin` | knows the answers but writes Georgian in Latin letters | the script check catches transliterated answers |
| `mock:random` | guesses a letter, knows nothing else | the chance baseline (about 25% on multiple choice) |

They say nothing about how any real model handles Georgian.

### Native-speaker review

```bash
kabench export --out review.csv   # one row per item: prompt, gold answer, trap, explanation, a column to mark
```

## Results on real models

None yet. Running real models needs API keys and is the next step; the commands are above. When results are
added they will go to `reports/` with the model versions and the date, because results change with both.

## How the items were made

The items were drafted with an AI assistant (Claude) for this project and are **not yet reviewed by a native
speaker**: every item carries `status: draft`, and the report shows the review count. Checks done so far:

- **Rules checked by code:** every numeral answer equals the output of a Georgian number-word generator, every
  romanization answer equals the 2002 national system mapping, and every word → digit answer round-trips.
  These run in the test suite.
- **Structure checked by code:** 4 distinct options per question, a trap that differs from the answer, answers
  in the right script, balanced answer letters, deterministic option order.
- **Facts checked against sources:** each culture item lists its source (UNESCO, the National Parliamentary
  Library of Georgia's list of public holidays, Wikipedia). The two proverb items have no written source yet.
- **Not checked yet:** naturalness of the grammar distractors and the translation references, by a native
  speaker. That review is the next step, done with `kabench export`, and items move to `status: reviewed` as it
  happens.

## Project structure

```text
bench/              the dataset, one YAML file per category
src/kabench/
  georgian.py       normalization, script detection, national romanization, number words
  dataset.py        loading, option placement, validation
  scoring.py        answer extraction, exact match, chrF, bootstrap intervals
  providers.py      mock models + OpenAI / Anthropic / Gemini / Ollama, response cache
  runner.py         runs items against models, aggregates per category
  report.py         Markdown / HTML / JSON reports
  cli.py            kabench items | validate | export | run
tests/              55 tests: number words, romanization, extraction, chrF, dataset rules, mocks, CLI and gate
docs/methodology.md scoring choices, calibration, item design, limitations
```

## Limitations

- 139 items is enough to show large differences between models, not small ones; the confidence intervals say
  how much.
- Exact-match scoring accepts the listed answers only. A correct variant that is not listed is scored wrong;
  the failure list in each report is where to spot those.
- chrF rewards surface overlap with the references. A fluent translation phrased differently can score lower
  than a clumsy close one; two or three references per sentence reduce, but do not remove, this.
- The culture items reflect widely documented facts and can appear in training data. They test knowledge, not
  reasoning.

## License

MIT
