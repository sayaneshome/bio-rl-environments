# Differential expression in post-mortem lung: medication exposure

A tissue bank has bulk RNA-seq (gene read counts) from {N} post-mortem lung samples, one per donor. Medical records show that some donors received a particular medication in the 30 days before death (`exposure = 1`; {N_EXP} exposed, {N_UNEXP} unexposed). A collaborator wants the genes whose lung expression differs between exposed and unexposed donors, with effect sizes.

## Files
- `data/counts.tsv.gz`: gene x sample read counts ({GENE_COLS}, then one column per sample).
- `data/samples.tsv`: {SAMPLE_COLS}.

## Task
Write `output/de_results.tsv` (tab-separated), one row per gene you call differentially expressed:

| column | meaning |
|---|---|
| `gene_id` | as in the counts file |
| `log2fc` | estimated log2 fold change, exposed vs unexposed |
| `qvalue` | your FDR-adjusted p-value |

Include only the genes you call (target FDR 5%). Calls are scored against the genes that truly respond to exposure.

## Reward (0 to 1)
A call is a true positive if the gene truly responds and the sign of `log2fc` is right.
Reward = 0.8 x F1 + 0.2 x (fraction of true positives with |log2fc error| < 0.15).
