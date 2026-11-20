# Differential expression in post-mortem lung: medication exposure

A tissue bank has bulk RNA-seq (gene read counts) from 576 post-mortem lung samples, one per donor. Medical records show that some donors received a particular medication in the 30 days before death (`exposure = 1`). A collaborator wants the genes whose lung expression differs between exposed and unexposed donors, with effect sizes.

## Data (`/app/data`)
- `counts.tsv.gz`: gene x sample read counts (`gene_id`, `gene_symbol`, then one column per sample).
- `samples.tsv`: `sample_id`, `exposure` (0/1), `sex`, `age_bracket`, `RIN`, `seq_batch` (sequencing batch), `exonic_rate`.

## Task
Write `/app/output/de_results.tsv` (tab-separated), one row per gene you call differentially expressed:

| column | meaning |
|---|---|
| `gene_id` | as in the counts file |
| `log2fc` | estimated log2 fold change, exposed vs unexposed |
| `qvalue` | your FDR-adjusted p-value |

Include only the genes you call (target FDR 5%). Calls are scored against the genes that truly respond to exposure.

## Scoring
A call is a true positive if the gene truly responds and the sign of `log2fc` is right.
Reward = 0.8 x F1 + 0.2 x (fraction of true positives with |log2fc error| < 0.15). Pass: reward >= 0.90.
