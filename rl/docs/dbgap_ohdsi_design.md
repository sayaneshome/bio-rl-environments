# Design notes: OHDSI phenotypes and dbGaP harmonization (training versions)

Two reinforcement-learning environments built from expert decisions in open biomedical data. Unlike our earlier one-shot evaluations, each is packaged for **training**: many short episodes, a 0–1 reward per episode, a held-out test split, difficulty tiers checked against real model runs, and one shared interface.

| | OHDSI phenotypes | dbGaP harmonization |
|---|---|---|
| Episode | Write the concept set (condition codes) that defines one phenotype | Choose the variables, and each one's role, that derive one phenotype in one cohort |
| Answers from | Expert phenotype authors (OHDSI Phenotype Library) | TOPMed Data Coordinating Center curators' harmonization code |
| Episodes | 227 (153 train, 74 test) | 560 (427 train, 133 test) |
| Coverage | 227 phenotypes, plus 40 warm-up single-concept ones among them | 77 phenotypes × 29 cohorts |
| Agent tools | Offline OMOP vocabulary browser: search, parents, children, descendants, "expand my answer" | Cohort variable catalog with a search helper |
| Reward | Overlap of the **expanded** code sets (expert vs agent), half unweighted, half weighted by real-world record counts | Role-scored match: age 0.2, measurement 0.5, supporting variables 0.3 |
| Test split | By phenotype group (near-duplicates stay together) | **By phenotype**: 23 test phenotypes never appear in training |

## Calibration (24 stratified test episodes per model, run blind)

Each model ran in an empty folder with only the episode's instruction, data and tools: no keys, no grader, no internet.

| Environment | Model | Easy | Medium | Hard | Mean | Solved (≥0.9) |
|---|---|---|---|---|---|---|
| OHDSI | Opus 5.5 | 0.93 | 0.65 | 0.63 | **0.74** | 50% |
| OHDSI | Haiku 5.5 | 0.91 | 0.70 | 0.56 | **0.72** | 46% |
| OHDSI | Keyword baseline | | | | 0.46 | |
| dbGaP | Opus 5.5 | 0.84 | 0.79 | 0.52 | **0.72** | 42% |
| dbGaP | Haiku 5.5 | 0.84 | 0.55 | 0.60 | **0.66** | 29% |
| dbGaP | Keyword baseline | | | | 0.33 | |

What this shows:
- **Useful training signal.** 14 of 24 OHDSI episodes and 17 of 24 dbGaP episodes landed between 0.1 and 0.9 for at least one model, the range where RL learns most. Only 4% scored near zero.
- **Difficulty tiers hold.** Easy episodes score about 0.84–0.93 and hard ones 0.52–0.63, even for Opus.
- **Models clearly beat the keyword baselines,** so the reward rewards real work, not name matching.
- **Small Opus–Haiku gap.** With 24 episodes per model the gap is within noise. Larger runs are needed before comparing models.
- **Tools make the task fairer, not trivial.** In the earlier one-shot OHDSI evaluation (80 phenotypes in one job, no hierarchy, exact-ID scoring) models scored 0.49–0.50. Per-episode work with a vocabulary browser and expanded-set scoring gives 0.72–0.74, and hard episodes stay hard.

## Variants: thousands of training episodes from the same expert answers

`common/make_variants.py` makes each episode into several variants that keep the expert answer but change the surface, so memorised answers stop working and the agent has to redo the reasoning.

| Change | dbGaP | OHDSI |
|---|---|---|
| Random IDs (always) | variable and table IDs, including inside descriptions | every concept ID in the vocabulary |
| Shuffled rows (always) | ✓ | ✓ |
| Familiar name hidden | concept name → `target_phenotype` (50%) | phenotype name withheld (30%) |
| Hints removed | 30% or 60% of irrelevant variables dropped (50%); variable names masked (20%) | record counts withheld (30%) |
| Tool removed | n/a | no hierarchy browser (25%) |

| | Base episodes | Train variants | Test variants |
|---|---|---|---|
| dbGaP | 560 | 3,416 (8 per train episode) | 133 |
| OHDSI | 227 | 1,836 (12 per train episode) | 74 |

Variants are rebuilt from (episode, seed) on demand, so only the episode lists are stored. Use them as `Env(...).episodes("train_variants")`.

**Checks:**
- **Self-check:** the expert answer, written in each variant's IDs, scores 1.0 on all 5,459 variants, and an empty answer scores below 0.1.
- **Memorised IDs fail:** the expert answer in the original IDs scores 0.00 on OHDSI variants and 0.08 on dbGaP variants. The dbGaP points come from constant-by-design phenotypes, where knowing the study design legitimately earns credit.
- **No leaks:** no original dbGaP IDs appear in variant workspaces.
- **Models still behave.** On test variants of the same 24 calibration episodes, scores stayed close to the base runs. Single runs vary from episode to episode, so judge on averages.

| | Base | Variant |
|---|---|---|
| dbGaP Opus | 0.72 | 0.79 |
| dbGaP Haiku | 0.66 | 0.66 |
| OHDSI Opus | 0.74 | 0.72 |
| OHDSI Haiku | 0.72 | 0.70 |

**Reward fix found by the self-check:** in dbGaP an empty answer used to earn 0.25 for phenotypes needing no age variable (credit for "correctly" listing no age). An answer with no measurement variables now scores 0 unless it declares the phenotype constant. RL agents find free points like this quickly.

## Design choices

**OHDSI: scoring expanded code sets.** Expert and agent concept-set expressions are both expanded over one fixed OMOP hierarchy, so equivalent answers (a parent with descendants, or its children listed) score the same. The hierarchy and record counts come from OHDSI's public vocabulary server (ATLAS WebAPI). Our offline expansion matched the server's on 99.9% of codes. The vocabulary subset has 97,585 concepts and 483,591 ancestor links, covering every concept used in any library phenotype and all descendants of the expert answers. The agent's browser and the grader read the same files, so the agent sees exactly the hierarchy it is graded on.

**OHDSI: removed trivial episodes.** 63% of library phenotypes are a single concept with descendants. A keyword search solves those (baseline 0.92), so 276 were dropped and 40 kept as warm-up episodes.

**dbGaP: all curator units.** All 668 TOPMed harmonization units for the 29 open-access cohorts are included, grouped into 560 phenotype–cohort episodes. The role of every variable was labelled by reading the curators' R code (Claude Opus, the same method as the original benchmark). Concepts with constant-by-design values are kept, because recognising them is part of the skill.

**Checks run on both.** The answer key scores 1.000 on every episode and an empty answer scores 0.00–0.05.

## Layout

```
common/env.py            Env(name): episodes(split), reset(ep, dir) -> workspace, score(ep, dir) -> reward
common/run_episodes.py   run a Claude model blind on episodes (claude -p), one fresh workspace each
ohdsi_phenotypes/        episode.py, vocab_lib.py, tools/vocab.py, instruction_template.md, data/, episodes/, keys/
dbgap_harmonization/     episode.py, tools/search_catalog.py, instruction_template.md, data/catalogs/, episodes/, keys/
builders/                scripts that rebuild both environments from the raw sources
results/                 one CSV per run, one row per episode
```

## Use

```python
from common.env import Env
env = Env("ohdsi_phenotypes")            # or "dbgap_harmonization"
ep = env.episodes("train")[0]
work = env.reset(ep, "/tmp/ws")           # instruction.md, data and tools for this episode
# ... the agent writes /tmp/ws/output/answer.json ...
print(env.score(ep, work))                # {"reward": 0.0-1.0, ...component scores}
```

Run a model on a sample of episodes:
```
python common/run_episodes.py --env dbgap_harmonization --split test --model opus --n 24 --workers 3
```

**Keys:** `keys/test_keys.json` must stay private. Never copy `keys/` into a workspace or a public repository.

## Limits and next steps

- **Expert review.** Both keys are single expert decisions; equally valid alternatives can score below 1. The blinded expert review in the benchmark's NEXT_STEPS applies here too.
- **Larger calibration.** Run all test episodes with each model, and with repeats, before using tiers to schedule training.
- **Memorisation check.** Both sources are public on GitHub. Run with data withheld to measure recall.
- **Vocabulary coverage.** The OHDSI hierarchy covers concepts used in the Phenotype Library, not the full OMOP vocabulary. A full Athena download would remove this limit.
- **LLM judge.** The dbGaP benchmark's shadow-mode judge can be added as a second reward for equivalent answers.
