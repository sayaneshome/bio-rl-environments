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

### The 29 cohorts
Mean score is the code score averaged over the four Claude models. Within each kind, cohorts are listed hardest first. More detail, including dbGaP accessions and curator statistics, is in [COHORTS.md](COHORTS.md).

| Cohort | Full name | What it is | Kind | Pairs | Catalog | Mean score |
| --- | --- | --- | --- | --- | --- | --- |
| FHS | Framingham Heart Study | Framingham, MA, multi-generation: Original (1948), Offspring, Omni 1, Gen 3, New Offspring Spouse, Omni 2 | Large | 22 | 63,606 variables, 469 tables | 0.34 |
| CARDIA | Coronary Artery Risk Development in Young Adults | Black and White young adults (18–30 at entry) from 4 US cities; repeated exams since 1985–86 | Large | 6 | 9,612 variables, 328 tables | 0.38 |
| MESA | Multi-Ethnic Study of Atherosclerosis | Four ethnic groups at 6 US sites, free of clinical CVD at entry (2000–02); plus Family and Air arms | Large | 14 | 22,252 variables, 97 tables | 0.41 |
| ARIC | Atherosclerosis Risk in Communities | Community-based, middle-aged adults from 4 US communities; repeated visits since 1987 | Large | 14 | 19,741 variables, 311 tables | 0.45 |
| WHI | Women's Health Initiative | Postmenopausal women 50–79; clinical trials plus observational study (1993–98), extension follow-up | Large | 23 | 7,289 variables, 99 tables | 0.54 |
| JHS | Jackson Heart Study | African American adults in Jackson, MS; baseline 2000–04 | Large | 11 | 4,370 variables, 74 tables | 0.54 |
| CHS | Cardiovascular Health Study | Adults 65+; original cohort 1989–90 plus an African American cohort added in year 5 | Large | 16 | 14,901 variables, 70 tables | 0.55 |
| GALA II | Genes-Environments and Admixture in Latino Asthmatics | Latino youth with and without asthma | Focused | 3 | 32 variables, 5 tables | 0.51 |
| CRA | Genetic Epidemiology of Asthma in Costa Rica | Asthma families in Costa Rica | Focused | 4 | 39 variables, 5 tables | 0.64 |
| SAS | Samoan Adiposity Study | Samoan adults (adiposity study) | Focused | 4 | 182 variables, 4 tables | 0.76 |
| BAGS | Barbados Asthma Genetics Study | Asthma families in Barbados | Focused | 3 | 54 variables, 5 tables | 0.76 |
| CFS | Cleveland Family Study | Family study of sleep apnea (Cleveland), multiple visits | Focused | 8 | 2,339 variables, 5 tables | 0.79 |
| HVH | Heart and Vascular Health Study | Case-control study of incident cardiovascular events | Focused | 6 | 38 variables, 4 tables | 0.80 |
| GeneSTAR | Genetic Study of Atherosclerosis Risk | Families of people with early-onset coronary disease | Focused | 3 | 157 variables, 5 tables | 0.80 |
| HCHS/SOL | Hispanic Community Health Study / Study of Latinos | Hispanic/Latino adults of diverse backgrounds in 4 US cities (2008–11) | Focused | 9 | 293 variables, 5 tables | 0.82 |
| GENOA | Genetic Epidemiology Network of Arteriopathy | Hypertensive sibships: African American (Jackson) and non-Hispanic White (Rochester) arms | Focused | 9 | 1,122 variables, 40 tables | 0.83 |
| Amish | Genetics of Cardiometabolic Health in the Amish | Old Order Amish of Lancaster County, PA | Focused | 6 | 74 variables, 5 tables | 0.86 |
| COPDGene | Genetic Epidemiology of COPD | Current and former smokers with and without COPD | Focused | 9 | 368 variables, 7 tables | 0.88 |
| Mayo VTE (TOPMed) | Mayo Clinic VTE study, sequencing phase | Venous thromboembolism study, whole-genome sequencing | Focused | 5 | 59 variables, 4 tables | 0.89 |
| Mayo VTE (GENEVA) | Mayo Clinic VTE study, GWAS phase | Venous thromboembolism case-control study | Focused | 5 | 53 variables, 4 tables | 0.97 |
| WGHS | Women's Genome Health Study | Atrial fibrillation in women | Focused | 3 | 61 variables, 4 tables | 1.00 |
| GOLDN | Genetics of Lipid Lowering Drugs and Diet Network | Families studied for lipid response to fenofibrate and a high-fat meal | Small | 1 | 123 variables, 5 tables | 0.70 |
| SAGE | Study of African Americans, Asthma, Genes and Environment | African American youth with and without asthma | Small | 2 | 28 variables, 4 tables | 1.00 |
| CCAF | Cleveland Clinic Atrial Fibrillation Study | Atrial fibrillation case series | Small | 2 | 39 variables, 5 tables | 1.00 |
| MGH | Massachusetts General Hospital AF Study | Atrial fibrillation study | Small | 2 | 47 variables, 7 tables | 1.00 |
| Partners | Partners HealthCare Biobank | Hospital biobank sample (atrial fibrillation) | Small | 2 | 32 variables, 4 tables | 1.00 |
| VAFAR | Vanderbilt AF Ablation Registry | Atrial fibrillation ablation registry | Small | 2 | 31 variables, 4 tables | 1.00 |
| VU | Vanderbilt Atrial Fibrillation Registry | Atrial fibrillation registry | Small | 2 | 38 variables, 5 tables | 1.00 |
| DHS | Diabetes Heart Study | Families with type 2 diabetes; African American coronary calcium substudy | Small | 1 | 54 variables, 5 tables | 1.00 |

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
