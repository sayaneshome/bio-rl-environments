# Cross-tissue contamination in bulk RNA-seq

A multi-tissue biobank processed tissues in shared batches. Some {QUERY_TISSUES} libraries are suspected to contain RNA carried over from other tissues processed alongside them. You have {N_Q} query libraries and a reference panel of libraries from other donors.

## Files
- `data/query_counts.tsv.gz`, `data/query_samples.tsv`: the {N_Q} query libraries (gene read counts; {GENE_COLS}, then one column per library) and their recorded tissue.
- `data/reference_counts.tsv.gz`, `data/reference_samples.tsv`: {N_REF} reference libraries for each of {N_T} tissues (the query tissues plus the candidate contaminant tissues).

Candidate contaminant tissues: {CANDIDATES}.

## Task
For every query library, report each contaminating tissue and the fraction of the library's sequencing reads that came from it. A library can have no contaminant, one, or more than one. Report fractions as read fractions (0.03 = 3% of reads).

Write `output/contamination.json` with one entry for every query library:
```json
{"samples": [
  {"sample_id": "Q001", "contaminants": {"{EXAMPLE}": 0.042}},
  {"sample_id": "Q002", "contaminants": {}}
]}
```
Use tissue names exactly as listed. Fractions below 0.005 are treated as "absent".

## Reward (0 to 1)
Per library: 0.5 if the set of contaminating tissues is exactly right; 0.5 x the share of true contaminants whose fraction is within max(0.01, 25% of the true value) (for clean libraries this half is awarded when nothing is reported). A library missing from the output scores 0. Reward = mean over query libraries.
