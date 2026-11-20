# dbGaP phenotype harmonization benchmark

Tests whether an AI agent can do a core job in epidemiology: turning the raw variables of many cohort studies into one consistent phenotype definition, the way expert data curators do.

## The task
Large studies such as ARIC, Framingham, MESA and WHI each record the same health facts differently. "Current smoker" might be one derived yes/no variable in one study, two questionnaire items in another, and a different exam's form in a third. Before pooled analysis, a curator must pick, for each study, the exact variables that define the phenotype, plus the ones needed to correct, screen and date it.

The agent gets:
- **Target phenotypes**, each with its definition, data type, units or codes, and whether age at measurement is needed.
- **Each cohort's public dbGaP data dictionary**: variable names, descriptions, tables, coded values and summary statistics. This adds up to more than 140,000 variables across 29 cohorts.

It returns, for every phenotype–cohort pair, the dbGaP variable accessions (phv IDs) it would use. In v3 it also gives each variable's role.

## Why it matters
- **Real expert ground truth.** The reference answers are the variables chosen by TOPMed Data Coordinating Center curators, taken from their published harmonization code. They reflect judgement about visit, table, definition and data cleaning.
- **Not answerable from memory.** With the dictionaries withheld, Claude Opus recalled only five recurring age-variable accessions and none of the measurement variables.
- **It finds specific gaps.** Models do well on lookups but miss data-cleaning variables and adjudicated-event derivations.
- **Open data only.** No individual-level or controlled-access data is used.

## Versions
| Folder | Cohorts | Phenotypes | Pairs | Scored on |
|---|---|---|---|---|
| [`environments/v1_5cohorts`](environments/v1_5cohorts/instruction.md) | ARIC, CARDIA, CHS, JHS, MESA | 12 | 49 | variable set |
| [`environments/v2_8cohorts`](environments/v2_8cohorts/instruction.md) | + FHS, WHI, HCHS/SOL | 61 | 298 | variable set |
| [`environments/v3_roles_29cohorts`](environments/v3_roles_29cohorts/instruction.md) | 29 TOPMed cohorts | 26 judgement-heavy phenotypes | 197 | variable set and each variable's role |

The v3 phenotypes were chosen in advance by category, not by model failure: race/ethnicity, smoking, medications, fasting, sleep, and all prior and incident heart and blood-clot events.

The four roles in v3:
- **measurement:** supplies the value.
- **modifier:** corrects or screens it.
- **selector:** picks the sub-cohort, visit or record.
- **age:** age at measurement, or the timing variables needed to compute it.

Each version's input is `environment/data/target_concepts.json` (phenotypes and the cohorts to map) plus `environment/data/catalogs/<COHORT>_variables.tsv.gz` (the cohort's full public dictionary with summary statistics). The agent writes `harmonization.json`.

## Scoring
Primary score: deterministic code.

**v1 and v2**, per pair:
- 0.25: age variable correct (an age variable from the same visit population is accepted);
- 0.50: overlap of source tables;
- 0.25: overlap of exact variables.

**v3**, per pair: 0.2 age, 0.5 measurement and 0.3 supporting variables. Where curators used no supporting variables, the weights become 0.25 age and 0.75 measurement, and listing spurious ones costs 0.1.

In both, the reward is the mean over pairs. The pass mark of 0.70 was fixed before any model run.

## Results (blind, one attempt per run)
| Version | Run | Reward |
|---|---|---|
| v1 | Keyword baseline | 0.13 |
| v1 | Opus 5.5 with no data (memorisation check) | 0.22 |
| v1 | Opus 5.5 / Fable 5.2 | 0.686 / 0.705 |
| v2 | Keyword baseline | 0.21 |
| v2 | Opus 5.5 run 1 / run 2 / Fable 5.2 | 0.740 / 0.718 / 0.744 |

v3, broken down by role:

| Run | Reward | Age | Measurement | Supporting | CHD death | Incident events |
|---|---|---|---|---|---|---|
| Keyword baseline | 0.36 | 0.51 | 0.34 | 0.00 | | |
| Opus 5.5 | 0.719 | 0.88 | 0.73 | 0.14 | 0.36 | 0.45 |
| Fable 5.2 | 0.727 | 0.89 | 0.74 | 0.14 | 0.30 | 0.45 |
| Sonnet 5.5 | 0.654 | 0.80 | 0.67 | 0.14 | 0.32 | 0.44 |
| Haiku 5.5 | 0.456 | 0.72 | 0.41 | 0.00 | 0.19 | 0.10 |

Full table: `results/scores.csv`.

### LLM judge (secondary, shadow mode)
Code can't tell when a model chose a *different but equally valid* set of variables. A Claude Opus 5.5 judge rules on that one question for every pair that isn't an exact match: would the two sets give the same phenotype values for the same participants? It follows the LLM-as-a-Judge Handbook (ai-circle.org). Full spec: `judge/JUDGE_SPEC.md`.

**How it works:**
- **Labels:** EQUIVALENT (credit 1), MINOR_DIFFERENCE (0.5), NOT_EQUIVALENT (0), INSUFFICIENT_EVIDENCE. The last never counts as a pass.
- **Blinding:** the judge sees "Set A" and "Set B" without knowing which is the curators', and never sees model names.
- **Order:** every pair is judged in both orders. If the verdict flips, the pair goes to human review.
- **Evidence:** only catalog metadata. The model under test supplies only IDs and roles, so there is nothing it can use to give the judge instructions.
- **Output:** strict JSON. Anything invalid is recorded as a grader error, never a pass.

**Validation on 50 locked probes with known answers:**
- 50 of 50 correct;
- 0 of 32 wrong answers passed (95% upper bound 9.4%);
- 0 of 18 valid answers rejected;
- 0 verdicts changed when the order was swapped;
- 100% agreement between two repeat runs.

Four probes were relabelled after the judge correctly showed they were not true copies (WHI baseline self-report vs adjudicated outcomes); see `judge/results/error_notebook.md`.

**Status:** shadow mode. Judge results are reported next to the code score and don't replace it. Before the judge is used for decisions, experts will label pairs blind, compare their verdicts with the judge's, and agree a false-pass limit. Claude judging Claude carries a self-preference risk; it stays a known limitation until that comparison is done.

| Model | Code score | Code + judge | Pairs fully equivalent | Minor difference | Not equivalent | Needs review |
|---|---|---|---|---|---|---|
| Fable 5.2 | 0.727 | 0.782 | 109 / 197 | 43 | 23 | 22 |
| Opus 5.5 | 0.719 | 0.770 | 105 / 197 | 26 | 34 | 32 |
| Sonnet 5.5 | 0.654 | 0.746 | 106 / 197 | 44 | 30 | 17 |
| Haiku 5.5 | 0.456 | 0.500 | 63 / 197 | 22 | 100 | 12 |

"Code + judge" gives each pair the code score or the judge's credit, whichever is higher. Pairs counted as fully equivalent include exact matches.

**What the judge shows:**
- The code grader under-credits valid alternatives by 5–9 points for the top models.
- Sonnet moves from fail to pass once its valid alternatives count.
- Even so, only about 55% of pairs are fully equivalent to the curators' derivation.
- Haiku's gap is real: the judge rates 100 of its pairs not equivalent.

**Findings:**
- Models mostly choose too few variables rather than wrong ones (in v2, precision ≈ 0.70, recall 0.50–0.58).
- Nearly half of the curator variables they miss sit in tables the model already used. These are cleaning variables such as random-zero BP corrections, cohort identifiers and skip-logic questions.
- Failures agree across models: 34 of 197 v3 pairs score below 0.5 for both Opus and Fable.

## Limitations
- The curator key is one valid answer; some model "failures" are defensible alternatives. An expert review is planned; see [EXPERT_REVIEW.md](EXPERT_REVIEW.md).
- v3 role labels were produced by Claude Opus reading the curators' R code, with a 5-unit hand check. Timing variables are labelled inconsistently.
- Only one attempt per model per version so far.

## Running
Grading needs a key (not included; see `builders/README.md` to regenerate the dbGaP keys):
```bash
cd environments/v3_roles_29cohorts
OUTPUT=/path/to/harmonization.json DATA=environment/data python3 -m pytest -q -s tests/test_outputs.py
```
Run any Claude model blind (the setup used for every result here):
```bash
pip install pytest pandas
python tools/run_claude_agent.py --model opus --env environments/v3_roles_29cohorts --attempts 3
# --model: opus | fable | sonnet | haiku (or a full Claude model ID); needs the Claude Code CLI, logged in
```
All evaluations use Anthropic's Claude models only.

## Sources
- **dbGaP public-tier files** from ftp.ncbi.nlm.nih.gov/dbgap/studies, including ARIC phs000280, CARDIA phs000285, CHS phs000287, FHS phs000007, HCHS/SOL phs000810, JHS phs000286, MESA phs000209, WHI phs000200, GENOA phs001238, COPDGene phs000179, CFS phs000284 and Amish phs000956.
- **Ground truth:** github.com/UW-GAC/topmed-dcc-harmonized-phenotypes. Cite: Stilp AM, Emery LS, et al. *A System for Phenotype Harmonization in the NHLBI TOPMed Program.* Am J Epidemiol. 2021;190(10):1977–1992.
