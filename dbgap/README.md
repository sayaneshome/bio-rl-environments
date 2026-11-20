# dbGaP phenotype harmonization benchmark (29 cohorts)

Tests whether an AI agent can do a core job in epidemiology: turning the raw variables of 29 cohort studies into consistent phenotype definitions, the way expert data curators do.

Environment: [`environments/dbgap_harmonization_29cohorts`](environments/dbgap_harmonization_29cohorts/instruction.md)

## The task
Large studies such as ARIC, Framingham, MESA and WHI each record the same health facts differently. "Current smoker" might be one derived yes/no variable in one study, two questionnaire items in another, and a different exam's form in a third. Before pooled analysis, a curator must pick, for each study, the exact variables that define the phenotype, plus the ones needed to correct, screen, select and date it.

The agent gets:
- **26 target phenotypes** (`environment/data/target_concepts.json`): definition, data type, units or codes, whether age at measurement is needed, and the cohorts to map. That makes 197 phenotype–cohort pairs.
- **Each cohort's full public dbGaP data dictionary** (`environment/data/catalogs/<COHORT>_variables.tsv.gz`): variable names, descriptions, tables, coded values and summary statistics. That's more than 140,000 variables across 29 cohorts.

For every pair, the agent writes `harmonization.json`, listing each variable it would use (phv accession) and that variable's role:
- **measurement:** supplies the value.
- **modifier:** corrects or screens it.
- **selector:** picks the sub-cohort, visit or record.
- **age:** age at measurement, or the timing variables needed to compute it.

If a phenotype is constant by study design in a cohort, the agent must say so.

The phenotypes were chosen in advance by category, not by model failure: race/ethnicity, smoking, medications, fasting, sleep, and all prior and incident heart and blood-clot events, CHD death and follow-up start.

## Why it matters
- **Real expert ground truth.** The reference answers are the variables chosen by TOPMed Data Coordinating Center curators, taken from their published R harmonization code. They reflect judgement about visit, table, definition and data cleaning.
- **Not answerable from memory.** With the dictionaries withheld, Claude Opus recalled only five recurring age-variable accessions and none of the measurement variables.
- **It finds specific gaps.** Models do well on lookups but miss data-cleaning variables and adjudicated-event derivations.
- **Open data only.** No individual-level or controlled-access data is used.

**How the 29 cohorts differ:** see [COHORTS.md](COHORTS.md). Difficulty tracks how a cohort's data are organised. The 7 large multi-exam cohorts (ARIC, CARDIA, CHS, FHS, JHS, MESA, WHI; 106 pairs) are the hard core, at 0.22–0.61 mean per model. Focused genetic studies score about 0.84 for the top models, and small registries 0.96.

## Scoring

### Primary score: deterministic code
Per pair:
- 0.2 age;
- 0.5 measurement: half for the right source tables, half for the exact variables;
- 0.3 supporting variables (modifiers and selectors).

Where curators used no supporting variables, the weights become 0.25 age and 0.75 measurement, and listing spurious ones costs 0.1. Reward is the mean over the 197 pairs. The pass mark of 0.70 was fixed before any model run.

### Secondary score: Claude LLM judge (shadow mode)
Code can't tell when a model chose a *different but equally valid* set of variables. A Claude Opus 5.5 judge rules on that one question for every pair that isn't an exact match: would the two sets give the same phenotype values for the same participants? It follows the LLM-as-a-Judge Handbook (ai-circle.org). Spec: [`judge/JUDGE_SPEC.md`](judge/JUDGE_SPEC.md).

**How it works:**
- **Labels:** EQUIVALENT (credit 1), MINOR_DIFFERENCE (0.5), NOT_EQUIVALENT (0), INSUFFICIENT_EVIDENCE. The last never counts as a pass.
- **Blinding and order:** the judge sees "Set A" and "Set B" without knowing which is the curators', and never sees model names. Every pair is judged in both orders; if the verdict flips, the pair goes to human review.
- **Output:** strict JSON. Anything invalid is recorded as a grader error, never a pass.

**Validation on 50 locked probes with known answers:**
- 50 of 50 correct;
- 0 of 32 wrong answers passed (95% upper bound 9.4%);
- 0 verdicts changed when the order was swapped;
- 100% agreement between two repeat runs.

See `judge/results/`.

**Status:** shadow mode, reported next to the code score. It will be compared with blinded expert labels before it informs decisions. Claude judging Claude carries a self-preference risk, recorded as a known limitation.

## Results (blind, one attempt per model)
| Model | Code score | Age | Measurement | Supporting | CHD death | Incident events | Code + judge | Pairs fully equivalent |
|---|---|---|---|---|---|---|---|---|
| Keyword baseline | 0.36 | 0.51 | 0.34 | 0.00 | | | | |
| Fable 5.2 | 0.727 | 0.89 | 0.74 | 0.14 | 0.30 | 0.45 | 0.782 | 109 / 197 |
| Opus 5.5 | 0.719 | 0.88 | 0.73 | 0.14 | 0.36 | 0.45 | 0.770 | 105 / 197 |
| Sonnet 5.5 | 0.654 | 0.80 | 0.67 | 0.14 | 0.32 | 0.44 | 0.746 | 106 / 197 |
| Haiku 5.5 | 0.456 | 0.72 | 0.41 | 0.00 | 0.19 | 0.10 | 0.500 | 63 / 197 |

"Code + judge" gives each pair the code score or the judge's credit, whichever is higher. Full tables: `results/scores.csv` and `judge/results/judge_summary_v3.csv`.

**Findings:**
- Scores fall in line with model size.
- The code grader under-credits valid alternatives by 5–9 points for the top models. Even with the judge, only about 55% of pairs fully match the curators' derivation.
- All models miss the curators' correction, screening and selection variables, and score under 0.5 on adjudicated event phenotypes.
- Models mostly choose too few variables rather than wrong ones.

## Limitations
- The curator key is one valid answer; some model "failures" are defensible alternatives. An expert review is planned; see [EXPERT_REVIEW.md](EXPERT_REVIEW.md).
- Role labels were produced by Claude Opus reading the curators' R code, with a 5-unit hand check. Timing variables are labelled inconsistently.
- One attempt per model so far.
- All evaluation and judging uses Anthropic's Claude models only.

## Running
Grading needs a key (not included; see `builders/README.md` to regenerate it from public sources):
```bash
cd environments/dbgap_harmonization_29cohorts
OUTPUT=/path/to/harmonization.json DATA=environment/data python3 -m pytest -q -s tests/test_outputs.py
```
Run any Claude model blind:
```bash
pip install pytest pandas scikit-learn
python tools/run_claude_agent.py --model opus --env environments/dbgap_harmonization_29cohorts --attempts 3
# --model: opus | fable | sonnet | haiku (or a full Claude model ID); needs the Claude Code CLI, logged in
```

## Sources
- **dbGaP public-tier files** from ftp.ncbi.nlm.nih.gov/dbgap/studies for 29 studies. The full list is in `environments/dbgap_harmonization_29cohorts/task.yaml`.
- **Ground truth:** github.com/UW-GAC/topmed-dcc-harmonized-phenotypes. Cite: Stilp AM, Emery LS, et al. *A System for Phenotype Harmonization in the NHLBI TOPMed Program.* Am J Epidemiol. 2021;190(10):1977–1992.
