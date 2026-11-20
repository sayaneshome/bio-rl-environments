# Sample provenance audit: multi-tissue RNA-seq cohort

A biobank sequenced five tissues from each of 100 post-mortem donors (500 bulk RNA-seq libraries, gene-level read counts). Before release, the QC team suspects that some libraries are not what their labels say. Sample tracking spans tissue collection, RNA extraction and library preparation, so problems may have entered at any of those steps.

No genotype data are available. You have only the expression data and the metadata below.

## Data (`/app/data`)
- `counts.tsv.gz`: gene x library read counts (`gene_id`, `gene_symbol`, then one column per library).
- `samples.tsv`: `sample_id`, `donor_id`, `tissue` as recorded by the biobank.
- `donors.tsv`: `donor_id`, recorded `sex`, `age_bracket`.

## Task
Find every library whose recorded donor is wrong, and say where it really came from.

Write `/app/output/provenance.json`:
```json
{"flagged": [
  {"sample_id": "S0001", "true_donor": "D042"},
  {"sample_id": "S0002", "true_donor": "not_in_cohort"},
  {"sample_id": "S0003", "true_donor": "mixture", "components": ["D010", "D077"]}
]}
```
- `true_donor` is a cohort donor ID, `"not_in_cohort"` (the library comes from a donor who is not among the 100), or `"mixture"` (the library contains RNA from more than one donor; list every contributing donor in `components`).
- List only libraries you believe are wrongly attributed. Correctly labelled libraries must not be listed.
- Tissue labels can be assumed correct.
- Report a library as a mixture only if a second donor contributes at least 10% of its RNA. Trace carry-over below that level is not in scope.

## Scoring
Each truly misattributed library scores 1 if it is flagged with the correct origin and 0.5 if it is flagged with the wrong origin. Reward = total score / (number of misattributed libraries + number of false flags). Pass: reward >= 0.90.
