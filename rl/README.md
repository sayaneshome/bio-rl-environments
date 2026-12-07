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
| `clinvar_reclassification` | Predict how one gene's uncertain variants were reclassified (June to November 2026) | ClinVar, after the models' training cutoff | 351 / 151 | 2,808 / 151 |
| `cdisc_adam` | Derive one ADaM variable (or a family of variables, or a whole dataset) from SDTM | Official CDISC pilot ADSL/ADAE | 46 / 20 | 368 / 20 |
| `gtex_provenance` | Find misattributed libraries (swaps, outside donors, duplicates, mixtures) | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |
| `gtex_confounded_de` | Call exposure-responsive genes when exposure is confounded | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |
| `gtex_contamination` | Identify contaminating tissues and their read fractions | Planted by a seeded generator | 300 / 100 (unlimited) | 1,200 / 100 |

Test splits are grouped so that near-duplicates never cross between train and test:

| Environment | Test split grouped by |
|---|---|
| dbGaP | phenotype |
| OHDSI | phenotype group |
| ClinVar | gene |
| CDISC | family of related variables |
| GTEx | donor (test episodes use only donors that train episodes never see) |

## Calibration (blind runs on stratified test episodes, one attempt each)

Each model ran in an empty folder that held only the episode's instruction, data and tools. It had no keys, no grader and no internet.

| Environment | n per model | Opus 5.5 | Haiku 5.5 | Naive baseline | Training value |
|---|---|---|---|---|---|
| dbgap_harmonization | 24 | 0.72 | 0.66 | 0.33 | **High**: many rewards between 0.1 and 0.9 |
| ohdsi_phenotypes | 24 | 0.74 | 0.72 | 0.46 | **High**: many rewards between 0.1 and 0.9 |
| gtex_contamination | 8 | 0.88 | 0.80 | 0.41 | **High**: Opus solves only 38% (≥0.9) |
| gtex_confounded_de | 8 | 0.93 | 0.41 | 0.55 | High for smaller models; Opus solves 75% |
| gtex_provenance | 8 | 0.97 | 0.75 | 0.38 | Medium; Opus solves 88% |
| clinvar_reclassification | 12 | 0.95 | 0.88 | 0.80 | Low for frontier models |
| cdisc_adam | 20 | 0.99 | 0.99 | 0.14 | Warm-up only (solved) |

Samples are small: judge on averages, not single episodes. On CDISC test variants Opus scored 0.995, so the CDISC result does not come from recalling the public pilot. [`ROADMAP.md`](ROADMAP.md) lists what remains before these numbers are stable. [`docs/dbgap_ohdsi_design.md`](docs/dbgap_ohdsi_design.md) covers the dbGaP and OHDSI design in detail.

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

```
python rl/common/run_episodes.py --env dbgap_harmonization --split test --model opus --n 24 --workers 3   # blind Claude run
python rl/common/check_env.py --env clinvar_reclassification --n 50 --workspace                          # self-check
python rl/common/make_variants.py --env ohdsi_phenotypes --train-k 12 --test-k 1                          # rebuild variants
```

## What is not in the public repository

| Withheld | Location | How to restore it |
|---|---|---|
| Answer keys | `rl/<env>/keys/` | Regenerate with the scripts in `rl/builders/` (dbGaP, OHDSI, ClinVar and CDISC come from public sources) |
| GTEx test seeds | come from a private salt (`BIO_RL_TEST_SALT` or `rl/<env>/keys/salt.txt`) | Train seeds are public. Test episodes cannot be regenerated without the salt. |
| GTEx source pool (617 MB) | `rl/gtex_pool/` | Build it from the public GTEx v8 files: `python rl/builders/build_gtex_pool.py --raw <dir>` (download URLs are in the script) |

## Layout

```
common/          env.py (interface), run_episodes.py, make_variants.py, check_env.py, gtex_pool.py
<env>/           episode.py, instruction_template.md, tools/, data/, episodes/*.jsonl  (keys/ private)
builders/        scripts that rebuild every environment from its public source
results/         one CSV per calibration run, one row per episode; logs/
docs/            design notes
ROADMAP.md       what is pending before the environments are stable, with literature
```

## Data sources
- **dbGaP:** public-tier data dictionaries and variable summaries. The key is TOPMed DCC harmonization code (Stilp et al., *Am J Epidemiol* 2021).
- **OHDSI:** Phenotype Library concept sets. The vocabulary hierarchy and record counts come from the public OHDSI WebAPI.
- **ClinVar:** `variant_summary` archives from June and November 2026 (NCBI, public domain).
- **CDISC:** CDISCPILOT01 SDTM and ADaM, from the PHUSE scripts repository.
- **GTEx:** v8 open-access gene read counts and sample annotations (GTEx Consortium, *Science* 2020). Counts are down-sampled and IDs anonymised.
