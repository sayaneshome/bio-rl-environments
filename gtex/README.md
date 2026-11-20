# GTEx RL environments

Three agentic environments built on GTEx v8 open-access RNA-seq gene read counts. Each gives a continuous reward in [0, 1] and has a pass mark.

The ground truth is planted by construction in real GTEx libraries. The answers are therefore not in GTEx, in papers or in model training data, even though the expression data are public. Donor and sample IDs are anonymised and every library is randomly down-sampled, so files cannot be matched back to public GTEx files.

| Environment | What the agent must do | Naive approach | Pass mark |
|---|---|---|---|
| `gtex-sample-provenance` | Audit 500 libraries (5 tissues × 100 donors) and find every library whose recorded donor is wrong, without genotype data | ~0.28 | 0.90 |
| `gtex-confounded-de` | Call the genes that respond to a medication exposure in 576 post-mortem lung samples, with effect sizes | 0.32 | 0.90 |
| `gtex-contamination-deconvolution` | For 90 libraries, identify tissues contaminating the sample and their read fractions, using a reference panel | 0.44–0.69 | 0.85 |

## Environment details
| Environment | Inputs (`environment/data/`) | Agent output | Scoring |
|---|---|---|---|
| [gtex-sample-provenance](gtex-sample-provenance/instruction.md) | `counts.tsv.gz` (genes × 500 libraries), `samples.tsv` (recorded donor and tissue), `donors.tsv` (recorded sex, age bracket) | `provenance.json`: each misattributed library with its true donor, `not_in_cohort`, or `mixture` + contributing donors | 1 per library flagged with the correct origin, 0.5 with the wrong origin, divided by (misattributed + false flags) |
| [gtex-confounded-de](gtex-confounded-de/instruction.md) | `counts.tsv.gz` (genes × 576 lung samples), `samples.tsv` (exposure, sex, age bracket, RIN, sequencing batch, exonic rate) | `de_results.tsv`: called genes with log2 fold change and q-value | 0.8 × F1 (gene and direction) + 0.2 × share of true positives with fold-change error < 0.15 |
| [gtex-contamination-deconvolution](gtex-contamination-deconvolution/instruction.md) | 90 query libraries + a reference panel of 20 libraries for each of 10 tissues | `contamination.json`: contaminating tissues and read fractions per library | Per library: 0.5 for the exact set of tissues + 0.5 for fractions within max(0.01, 25%) |

## Results (blind, one attempt per model)
| Environment | Claude Opus 5.5 | Claude Fable 5.2 |
|---|---|---|
| gtex-sample-provenance | 1.00 | 1.00 |
| gtex-confounded-de | 0.974 | 0.995 |
| gtex-contamination-deconvolution | 0.972 | 0.983 |

Both models solve all three. These work well as training gyms, because the reward tracks method quality, but they are not hard benchmarks for frontier models.

## Running
Grading needs the private answer key (not included). With a key at `tests/hidden/key.json`:
```bash
cd gtex-confounded-de
OUTPUT=/path/to/de_results.tsv python3 -m pytest -q -s tests/test_outputs.py
```

## Data
GTEx v8 open-access gene read counts and sample annotations (GTEx Consortium, *Science* 2020). No protected GTEx data are used.
