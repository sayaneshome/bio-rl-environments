# Cross-tissue contamination in bulk RNA-seq

A multi-tissue biobank processed tissues in shared batches. Some lung, thyroid and subcutaneous adipose libraries are suspected to contain RNA carried over from other tissues processed alongside them. You have 90 query libraries and a reference panel of libraries from other donors.

## Data (`/app/data`)
- `query_counts.tsv.gz`, `query_samples.tsv`: 90 query libraries (gene read counts) and their recorded tissue.
- `reference_counts.tsv.gz`, `reference_samples.tsv`: 20 reference libraries for each of 10 tissues (the 3 query tissues plus the 7 candidate contaminant tissues).

Candidate contaminant tissues: Pancreas; Esophagus - Mucosa; Stomach; Liver; Testis; Muscle - Skeletal; Skin - Sun Exposed (Lower leg).

## Task
For every query library, report each contaminating tissue and the fraction of the library's sequencing reads that came from it. A library can have no contaminant, one, or more than one. Report fractions as read fractions (0.03 = 3% of reads).

Write `/app/output/contamination.json`:
```json
{"samples": [
  {"sample_id": "Q001", "contaminants": {"Liver": 0.042}},
  {"sample_id": "Q002", "contaminants": {}}
]}
```
Use tissue names exactly as listed. Fractions below 0.005 are treated as "absent".

## Scoring
Per library: 0.5 if the set of contaminating tissues is exactly right; 0.5 x the share of true contaminants whose fraction is within max(0.01, 25% of the true value) (for clean libraries this half is awarded when nothing is reported). Reward = mean over libraries. Pass: reward >= 0.85.
