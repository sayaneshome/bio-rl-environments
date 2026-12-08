# RL training environments

Seven reinforcement-learning environments built from open biomedical data. The one-shot benchmarks in the dataset folders (`dbgap/`, `ohdsi/`, `clinvar/`, `cdisc/`, `gtex/`) measure a model once. These environments are packaged for **training**:
- many short episodes, each with a 0–1 reward;
- a held-out test split;
- surface-changed variants of each episode;
- one shared interface;
- difficulty tiers checked against blind model runs.

| Environment | One episode | Answers from | Base episodes (train / test) | Variants (train / test) |
|---|---|---|---|---|
| `dbgap_harmonization` | Choose the variables, and each one's role, that derive one phenotype in one cohort | TOPMed DCC curators' harmonization code | 427 / 133 | 3,416 / 133 |
| `ohdsi_phenotypes` | Write the OMOP concept set for one phenotype, with an offline vocabulary browser | OHDSI Phenotype Library | 153 / 74 | 1,836 / 74 |
| `clinvar_reclassification` | Predict how a batch of uncertain variants were reclassified (June to November 2026) | ClinVar, after the models' training cutoff | 163 / 71 | 1,304 / 71 |
| `cdisc_adam` | Derive ADaM variables (ADSL, ADAE and BDS datasets such as ADVS, ADLB, ADQS, ADTTE) from SDTM, with a script that regenerates the output | Official CDISC pilot ADaM datasets | 67 / 35 | 536 / 35 |
| `gtex_provenance` | Find misattributed libraries (swaps, outside donors, duplicates, mixtures) | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |
| `gtex_confounded_de` | Call exposure-responsive genes when exposure is confounded | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |
| `gtex_contamination` | Identify contaminating tissues and their read fractions | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |

Test splits are grouped so that near-duplicates never cross between train and test:

| Environment | Test split grouped by |
|---|---|
| dbGaP | phenotype |
| OHDSI | phenotype group |
| ClinVar | gene family |
| CDISC | family of related variables |
| GTEx | donor (test episodes use only donors that train episodes never see) |

## Rewards

| Environment | Reward |
|---|---|
| OHDSI | Outcome-based. Both concept sets are applied to a synthetic population of 274k patients, and the reward is 0.5 × cohort overlap + 0.5 × code overlap. |
| dbGaP | Role-scored match to the curators. Variables proven equivalent from public summaries count as correct, such as duplicate-table copies, or a study average in place of individual readings. |
| ClinVar | Skill relative to a strong prior: 0.25 × accuracy + 0.75 × Brier improvement over the gene-context prior. Copying the prior scores about 0.17. |
| CDISC | Chance-corrected cell accuracy. It is multiplied by whether the agent's `derive.py` reproduces its output. |
| GTEx | Per-call F1 with an effect-size or fraction term. |

Every reward was audited against degenerate answers: answering everything, answering nothing, copying the prior, constant columns, and very broad concept sets. The audit scripts are in `common/` and `builders/`.

## Calibration

Each model ran in an empty folder that held only the episode's instruction, data and tools. It had no keys, no grader and no internet. The sample is 40 stratified test episodes per environment (all 35 for CDISC), with 3 attempts per model: 3,300 runs planned and 2,928 completed (Fable's GTEx runs hit an account spend limit).

Scores are mean reward ± standard error, clustered by episode:

| Environment | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Fable 5.2 | Learnable* |
|---|---|---|---|---|---|
| clinvar_reclassification | 0.36 ± 0.03 | 0.74 ± 0.03 | 0.51 ± 0.04 | 0.69 ± 0.04 | 70–100% |
| gtex_confounded_de | 0.37 ± 0.04 | 0.90 ± 0.01 | 0.83 ± 0.02 | † | 45–72% |
| gtex_contamination | 0.67 ± 0.02 | 0.86 ± 0.01 | 0.85 ± 0.01 | † | 70–100% |
| dbgap_harmonization | 0.60 ± 0.05 | 0.79 ± 0.04 | 0.76 ± 0.04 | 0.80 ± 0.04 | 50–70% |
| ohdsi_phenotypes | 0.76 ± 0.05 | 0.77 ± 0.05 | 0.78 ± 0.04 | 0.78 ± 0.04 | 42–47% |
| gtex_provenance | 0.81 ± 0.03 | 0.89 ± 0.02 | 0.87 ± 0.02 | † | 40–55% |
| cdisc_adam | 0.97 ± 0.01 | 0.96 ± 0.01 | 0.95 ± 0.02 | 0.98 ± 0.01 | 9–20% |

\* Share of episodes with a mean reward between 0.1 and 0.9, the band where RL gets a gradient. The range runs across models.

† Not run: the Fable runs hit an account spend limit. They will be rerun.

The full table, with easy/medium/hard tiers, pass@1, pass@3 and pass^3, is in [`results/summary/calib4/summary.md`](results/summary/calib4/summary.md).

What the calibration shows:
- **Training signal is available in six of the seven environments.** CDISC is the exception: even with the BDS datasets and the re-run code requirement it stays near saturation, so it works as a warm-up.
- **Hardened ClinVar is now hard.** No model averages above 0.74, and pass^3 is at most 0.30.
- **Difficulty tiers hold where they matter.** On dbGaP and OHDSI, easy episodes score about 0.9 and hard ones about 0.6 (Haiku on dbGaP: 0.83 and 0.46).
- **The tasks separate models.** Sonnet scores at least as well as Opus on six of the seven environments, and clearly better on ClinVar (0.74 vs 0.51) and confounded DE (0.90 vs 0.83). Haiku falls far behind on ClinVar, DE and dbGaP.
- **OHDSI barely separates models (0.76–0.78).** A key-ambiguity ceiling is likely, and expert adjudication is the next step (see `ROADMAP.md`).
- **Reliability is low.** pass^3 is well below pass@1 on the GTEx tasks, so models often solve an episode once but not every time.

## Variants: same expert answer, different surface

`common/make_variants.py` rebuilds each variant from (episode, seed) on demand, so only the episode lists are stored. Each variant changes the surface while keeping the expert answer:
- random IDs and shuffled rows, in every variant;
- in some variants, withheld hints: phenotype names, record counts, gene context or metadata columns;
- for CDISC, a random subset of subjects, remapped subject IDs, and every date shifted by a multiple of 4 years.

Checks:
- In every variant, the expert answer written in that variant's IDs scores 1.0.
- An empty answer scores 0.0.
- A memorised answer written in the original IDs scores about 0 on dbGaP, OHDSI, ClinVar and GTEx contamination variants.
- GTEx DE variants keep real gene IDs. There, fresh seeds protect against memorisation, not the variants.

## Use

```python
import sys; sys.path.insert(0, "rl")
from common.env import Env, ENVS
env = Env("gtex_contamination")
ep = env.episodes("train")[0]
work = env.reset(ep, "/tmp/ws")      # instruction.md, data and tools for this episode
# ... the agent writes the file named by env.output_file ...
print(env.score(ep, work))           # {"reward": 0.0-1.0, ...component scores}
```

| Tool | What it does |
|---|---|
| `common/run_episodes.py` | Blind runs: `--models haiku,sonnet,opus --k 3 --workers 12 --resume`. Models whose names start with `gpt-` run through OpenAI's Codex CLI. |
| `common/analyze.py` | Mean ± SE clustered by episode, pass@k, pass^k, learnable share |
| `common/filter_episodes.py` | Keeps the episodes whose pass rate for a target model is in a band (DAPO-style) |
| `common/curriculum.py` | Orders episodes into difficulty stages |
| `common/memorization_check.py` | Runs episodes with the data withheld, to detect recall |
| `common/check_env.py` | Self-check: expert answer = 1, empty answer = 0, no leaks |
| `common/grade.py` | Grades one workspace (for containers) |
| `docker/` | Graders in containers, with no network |

## What is not in the public repository

| Withheld | Location | How to restore it |
|---|---|---|
| Answer keys, OHDSI synthetic population, dbGaP accepted alternatives | `rl/<env>/keys/` | Regenerate with the scripts in `rl/builders/` |
| GTEx test seeds | come from a private salt (`BIO_RL_TEST_SALT` or `rl/<env>/keys/salt.txt`) | Train seeds are public. Test episodes cannot be regenerated without the salt. |
| GTEx source pool (617 MB) | `rl/gtex_pool/` | `python rl/builders/build_gtex_pool.py --raw <dir>` (download URLs are in the script) |
| Raw model answers and expert-review workbooks | `rl/results/answers/`, `rl/review/` | Private |

## Layout

```
common/          env.py (interface), run_episodes.py, analyze.py, filter_episodes.py, curriculum.py,
                 memorization_check.py, check_env.py, make_variants.py, grade.py, gtex_pool.py
<env>/           episode.py, instruction_template.md, tools/, data/, episodes/*.jsonl  (keys/ private)
builders/        scripts that rebuild every environment from its public source
docker/          container setup for graders
results/         one CSV per calibration run; summary/ tables; logs/
docs/            design notes
ROADMAP.md       what is pending, with literature
```

## Data sources
- **dbGaP:** public-tier data dictionaries and variable summaries. The key is TOPMed DCC harmonization code (Stilp et al., *Am J Epidemiol* 2021).
- **OHDSI:** Phenotype Library concept sets. The vocabulary hierarchy and record counts come from the public OHDSI WebAPI.
- **ClinVar:** `variant_summary` archives from June and November 2026 (NCBI, public domain).
- **CDISC:** CDISCPILOT01 SDTM and ADaM, from the PHUSE scripts repository.
- **GTEx:** v8 open-access gene read counts and sample annotations (GTEx Consortium, *Science* 2020). Counts are down-sampled and IDs anonymised.
