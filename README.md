# Bio RL environments

Agentic RL environments and benchmarks for biomedical data work, built on open data. Each environment gives an AI agent real data and a realistic task in a sandbox, and scores its output automatically.

| Folder | Environments | Data | What it tests |
|---|---|---|---|
| [`dbgap/`](dbgap/) | Phenotype harmonization, 3 versions (5 → 29 cohorts) | dbGaP public-tier data dictionaries and variable summaries | Choosing the study variables that define a phenotype across cohorts, the way expert curators do, including each variable's role |
| [`gtex/`](gtex/) | Sample provenance, confounded differential expression, contamination deconvolution | GTEx v8 open-access RNA-seq counts | Expression-based QC and statistics on real data, with problems planted where the answer is known |

## Results so far (blind, one attempt per run)

| Environment | Claude Opus 5.5 | Claude Fable 5.2 | Claude Sonnet 5.5 | Claude Haiku 5.5 | Pass mark |
|---|---|---|---|---|---|
| GTEx sample provenance | 1.00 | 1.00 | – | – | 0.90 |
| GTEx confounded expression | 0.97 | 0.995 | – | – | 0.90 |
| GTEx contamination | 0.97 | 0.98 | – | – | 0.85 |
| dbGaP harmonization, 5 cohorts | 0.69 | 0.71 | – | – | 0.70 |
| dbGaP harmonization, 8 cohorts | 0.74 / 0.72 | 0.74 | – | – | 0.70 |
| dbGaP role-scored, 29 cohorts | 0.72 | 0.73 | **0.65** | **0.46** | 0.70 |

- **The GTEx tasks are solved.** Their answers were planted, so a careful analyst (or model) can reconstruct them. They are useful as training gyms, because naive methods score 0.3–0.7.
- **The dbGaP tasks are harder.** The answers are real expert curation decisions. On the role-scored version, Opus, Fable and Sonnet all score 0.14 (Haiku 0.00) on finding the variables that correct, screen or select data, and under 0.5 on adjudicated event phenotypes.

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


