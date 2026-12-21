# Methodology

How the items are built, how answers are scored, how sure the numbers are, and where the benchmark can be
wrong.

## Item design

Every item tests one named skill (`category/subcategory` in the reports) and carries an explanation of the rule
behind the correct answer.

**Traps.** Each multiple-choice question has one *trap* option and each exact-answer item a *trap* answer: the
specific mistake a model makes when it lacks the skill, for example the genitive *წყალის instead of წყლის
(syncope ignored), *სამოცდაშვიდი for 37 (decimal reading of a twenty-based number) or a nominative subject with
an inversion verb. The two other options of a multiple-choice question are plainly wrong. Reports count how
often a model picks the trap, which separates "does not know the rule" from noise. `mock:trap` answers every
item with its trap, and the test suite asserts it scores exactly 0, so no trap can be accidentally correct.

**Control items.** Rules that change a word are paired with items where nothing changes (ქალაქი → ქალაქის, not
*ქალქის; წყალი → წყალმა in the ergative, not *წყლმა). A model that applies syncope to everything fails these,
so the category cannot be passed by over-generalizing.

**Option placement.** The loader places the correct option in slot `item position mod 4` within each file and
shuffles the wrong options with a seed derived from the item id. Answer letters are balanced (ა 16, ბ 15, გ 14,
დ 14), the order is identical on every machine, and a model that always answers ა gets about 25%.

**Original text.** Translation sentences and reading passages were written for this benchmark rather than taken
from a corpus, so they cannot have been memorized from one. Culture questions are about well-documented facts
and *can* appear in training data; they measure knowledge, not reasoning.

## How the items were made and checked

The items were drafted with an AI assistant (Claude) in December 2026 and have not yet been reviewed by a native
speaker. Each item has `status: draft` until it is.

| Check | Covers | How |
|---|---|---|
| Rule-generated gold answers | all 20 numeral items, 14 of 16 transliteration items | `tests/test_georgian.py` compares each answer with `number_to_words`, `words_to_number` and the 2002 romanization table |
| Structure | all items | `kabench validate`: 4 distinct options, trap ≠ answer, unique ids, answers in the target script |
| Scorer agreement | all items | `mock:reference` must score 100% and `mock:trap` 0% (tests and the CI gate) |
| Sources | 26 of 28 culture items | URL per item: UNESCO's intangible heritage list, the National Parliamentary Library of Georgia's public-holiday list, Wikipedia |
| Native-speaker review | none yet | `kabench export --out review.csv`, one row per item with a column to mark it |

Known open points for the review: the two proverb items (CU-27, CU-28) have no written source; the grammar
distractors must each be ungrammatical (not merely unusual) for the question to have one answer; translation
references should include the most natural phrasing.

## Answer extraction

The prompt asks for a final line `პასუხი: <answer>`. Extraction is tolerant because a benchmark should measure
Georgian, not format compliance:

- **Multiple choice**: the letter after the last `პასუხი:` / `Answer:` label; otherwise a bare letter at the start
  of the reply (Georgian letters, or Latin letters followed by `)` `.` `:`, so English prose starting with "A"
  is not read as ა); otherwise the full text of one option. Latin a/b/c(g)/d map to the same positions as
  ა/ბ/გ/დ.
- **Exact answers**: the text after the last label, else the last non-empty line. Markdown emphasis is removed.
- **Translation**: the whole reply, minus a leading `თარგმანი:` / `Translation:` label and surrounding quotes.

Anything that cannot be read is scored wrong and flagged `unparsed`, so a model that rambles shows up in the
flags column rather than silently losing points.

## Normalization

Exact answers are compared after Unicode NFC, folding Mtavruli to Mkhedruli (Georgian has no letter case, but
Mtavruli, U+1C90–U+1CBF, is used for all-caps text and some models emit it), lowercasing Latin, and removing
quotes, final punctuation and extra spaces. Hyphens are kept, since they are part of names like ვაჟა-ფშაველა.

## Script check

`georgian_ratio` is the share of letters that are Georgian. An answer expected in Georgian with less than half
Georgian letters is flagged `wrong_script`; for translations it scores 0. A model that answers "tsqlis" for
წყლის knows something, but a Georgian reader cannot use that answer, and it is a common failure of models with
little Georgian training data.

## Translation: chrF

chrF (Popović, 2015) is the character n-gram F-score with n = 1..6 and β = 2 (recall weighted more), computed on
text with whitespace removed, as sacrebleu does by default. Our implementation also lowercases and folds
Mtavruli, so it is close to but not bit-identical with sacrebleu. Each item has one to three references and the
best score counts.

Why characters: Georgian puts case, number, person and tense into word endings. A translation with the right
stem and a wrong ending (თამაშობს for თამაშობენ) is partly right; word-level BLEU scores it as fully wrong,
chrF gives it 87.

Calibration on this dataset:

| Comparison | chrF |
|---|---|
| Best *unrelated* reference from another item | median 16, max 31 |
| Second reference against the first reference of the same item | median 60, min 19, max 97 |

The 50-point pass line used in the per-item results sits above every unrelated sentence. The second row is the
limitation: two correct translations of the same sentence can score as low as 19 against each other (სად არის
ვაგზალი? vs სად არის რკინიგზის სადგური?). That is why items have several references, and why chrF is reported
as an average rather than as pass/fail in the category score.

## Aggregation and uncertainty

- Item score: 1/0 for multiple choice and exact answers, chrF/100 for translation.
- Category score: mean item score.
- Overall: unweighted mean of the category scores (macro average), so each skill counts the same.
- Uncertainty: a 95% percentile bootstrap interval (2,000 resamples, fixed seed) per category. With 13–28
  items, a model at 70% has an interval about 35 to 40 points wide. Two models whose intervals overlap
  widely should not be ranked against each other on that category.

## Real models

Real models are called with temperature 0 and a short Georgian system prompt ("you are taking a Georgian
language test, follow the instruction exactly and answer briefly"). Responses are cached by model and exact
prompt. A failed request is recorded with the `error` flag and scored 0 rather than stopping the run; the CLI
warns when that happens so an outage is not mistaken for a weak model.

No real-model results are included yet.

## Known weaknesses

- **Small n.** 139 items detect large gaps. A 5-point difference between two strong models is within noise.
- **Listed answers only.** An exact answer that is correct but not listed (a rare variant spelling) is scored
  wrong. Review the failure list in each report before drawing conclusions.
- **chrF is lexical.** It cannot tell a fluent paraphrase from a wrong translation that reuses the same words.
  An LLM judge or human rating would complement it.
- **Mock models read the gold data.** They test the scorer and the dataset, nothing else.
- **Not yet native-speaker reviewed** (see above).
