# Bio RL environments

Agentic RL environments and benchmarks for biomedical data work, built on open data. Each environment gives an AI agent real data and a realistic task in a sandbox, and scores its output automatically.

| Folder | Environments | Data | What it tests |
|---|---|---|---|
| [`dbgap/`](dbgap/) | Phenotype harmonization across 29 cohorts, with each variable's role scored | dbGaP public-tier data dictionaries and variable summaries | Choosing the study variables that define a phenotype across cohorts, the way expert curators do, including each variable's role |
| [`gtex/`](gtex/) | Sample provenance, confounded differential expression, contamination deconvolution | GTEx v8 open-access RNA-seq counts | Expression-based QC and statistics on real data, with problems planted where the answer is known |
| [`clinvar/`](clinvar/) | Time-split variant reclassification | ClinVar June vs November 2026 archives | Predicting how uncertain variants were reclassified *after* the models' training cutoff (uncontaminated by construction) |
| [`cdisc/`](cdisc/) | ADaM derivation (SDTM → ADSL + ADAE) | CDISC pilot clinical trial | Statistical programming: deriving analysis datasets from a real sponsor specification, including its errors |
| [`ohdsi/`](ohdsi/) | Phenotype concept sets | OHDSI Phenotype Library | Writing OMOP concept sets (includes, descendants, exclusions) for 80 clinical phenotypes |

## RL training environments ([`rl/`](rl/))

Every dataset above is also packaged as a **training** environment. Each one has:
- many short episodes, each with a 0–1 reward;
- a held-out test split;
- thousands of surface-changed variants;
- one shared `Env` interface.

Together there are 2,323 base episodes and about 11,300 variants across 7 environments. The GTEx environments are procedural generators, so they can produce unlimited episodes.

Blind calibration: 40 test episodes per environment, 3 attempts each. Scores are mean reward ± SE:

| Environment | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Fable 5.2 | Training value |
|---|---|---|---|---|---|
| ClinVar reclassification (hardened) | 0.36 | 0.74 | 0.51 | 0.69 | High |
| GTEx confounded DE | 0.37 | 0.90 | 0.83 | – | High |
| GTEx contamination | 0.67 | 0.86 | 0.85 | – | High |
| dbGaP harmonization | 0.60 | 0.79 | 0.76 | 0.80 | High |
| OHDSI concept sets (outcome reward) | 0.76 | 0.77 | 0.78 | 0.78 | Medium |
| GTEx provenance | 0.81 | 0.89 | 0.87 | – | Medium |
| CDISC ADaM | 0.97 | 0.96 | 0.95 | 0.98 | Warm-up only |

The Fable GTEx runs are pending: they hit an account spend limit.

See [`rl/README.md`](rl/README.md) for how to use them and [`rl/ROADMAP.md`](rl/ROADMAP.md) for what is pending.

## One-shot benchmark results (blind, one attempt per run)

| Environment | Claude Opus 5.5 | Claude Fable 5.2 | Claude Sonnet 5.5 | Claude Haiku 5.5 | Pass mark |
|---|---|---|---|---|---|
| GTEx sample provenance | 1.00 | 1.00 | – | – | 0.90 |
| GTEx confounded expression | 0.97 | 0.995 | – | – | 0.90 |
| GTEx contamination | 0.97 | 0.98 | – | – | 0.85 |
| dbGaP harmonization, 29 cohorts | 0.72 | 0.73 | **0.65** | **0.46** | 0.70 |
| ClinVar time-split reclassification | 0.88 | 0.91 | – | – | 0.85 |
| CDISC ADaM derivation | 0.98 | 0.999 | – | – | 0.90 |
| OHDSI phenotype concept sets | **0.49** | **0.50** | – | – | 0.70 |

- **The GTEx tasks are solved.** Their answers were planted, so a careful analyst (or model) can reconstruct them. They are useful as training gyms, because naive methods score 0.3–0.7.
- **ClinVar and CDISC are solved.** ClinVar is uncontaminated by design, since its answers postdate the training cutoff, yet both models learn the patterns from gene context. CDISC uses a public pilot study the models already know.
- **OHDSI phenotypes are hard.** Both models fail, agreeing with expert phenotype authors on only about 37% of included concepts; an equivalence check is still to come.
- **The dbGaP tasks are harder.** The answers are real expert curation decisions. On the 29-cohort benchmark, Opus, Fable and Sonnet all score 0.14 (Haiku 0.00) on finding the variables that correct, screen or select data, and under 0.5 on adjudicated event phenotypes.

Scoring is deterministic code first. A validated Claude LLM judge (shadow mode) also credits equally valid alternative answers on dbGaP: with it, Opus reaches 0.77, Fable 0.78, Sonnet 0.75 and Haiku 0.50. All evaluations use Anthropic's Claude models through Claude Code. Any Claude model can be run blind with [`dbgap/tools/run_claude_agent.py`](dbgap/tools/run_claude_agent.py).

## What is not in this repository
To keep the benchmarks usable for evaluation, **answer keys, reference solutions, expert notes and raw model outputs are held privately**. The graders (`tests/test_outputs.py`) expect a `tests/hidden/key.json` that is not included.
- For dbGaP, keys can be regenerated from the public TOPMed documentation with the scripts in `dbgap/builders/`.
- For GTEx, the planted answers are private. Contact us to have a model evaluated.

## Environment format
Each environment folder follows the same layout:
- `instruction.md`: the prompt the agent sees;
- `environment/data/`: inputs, mounted at `/app/data`;
- `tests/`: the grader, which writes a reward in [0, 1];
- `run-tests.sh` and `task.yaml`: metadata.

The agent writes its answer to `/app/output/`.

## Data sources and terms
- **GTEx:** open-access gene read counts and sample annotations, GTEx v8 (GTEx Consortium, *Science* 2020). Donors and samples are anonymised and all counts are randomly down-sampled.
- **dbGaP:** public-tier files only (data dictionaries and aggregate variable summaries). No individual-level or controlled-access data.
- **Curation ground truth:** TOPMed DCC harmonized phenotype documentation. Cite: Stilp AM, Emery LS, et al. *Am J Epidemiol* 2021;190(10):1977–1992.


- **OHDSI:** OHDSI Phenotype Library concept sets (Apache-2.0); vocabulary hierarchy and record counts from the public OHDSI WebAPI.
- **ClinVar:** NCBI ClinVar `variant_summary` archives (public domain).
- **CDISC:** CDISCPILOT01 SDTM and ADaM pilot data, from the PHUSE scripts repository.

## License
The code in this repository is released under the [MIT License](LICENSE). The data files remain under their sources' terms (above): cite GTEx, TOPMed and ClinVar when you use them.
