# Sample provenance audit: multi-tissue RNA-seq cohort

A biobank sequenced {N_TISSUES} tissues ({TISSUES}) from each of {N_DONORS} post-mortem donors ({N_LIB} bulk RNA-seq libraries, gene-level read counts). Before release, the QC team suspects that some libraries may not be what their labels say. Sample tracking spans tissue collection, RNA extraction and library preparation, so problems may have entered at any of those steps. There may be several problems, or none.

No genotype data are available. You have only the expression data and the metadata below.

## Files
- `data/counts.tsv.gz`: gene x library read counts ({GENE_COLS}, then one column per library).
- `data/samples.tsv`: `sample_id`, `donor_id`, `tissue` as recorded by the biobank.
- `data/donors.tsv`: {DONOR_COLS}.

## Task
Find every library whose recorded donor is wrong, and say where it really came from.

Write `output/provenance.json`:
```json
{"flagged": [
  {"sample_id": "S0001", "true_donor": "D042"},
  {"sample_id": "S0002", "true_donor": "not_in_cohort"},
  {"sample_id": "S0003", "true_donor": "mixture", "components": ["D010", "D077"]}
]}
```
- `true_donor` is a cohort donor ID, `"not_in_cohort"` (the library comes from a donor who is not among the {N_DONORS}), or `"mixture"` (the library contains RNA from more than one donor; list every contributing donor in `components`, including the recorded one if it contributes).
- List only libraries you believe are wrongly attributed. Correctly labelled libraries must not be listed. If you find no problems, write `{"flagged": []}`.
- Tissue labels can be assumed correct.
- Report a library as a mixture only if a second donor contributes at least 10% of its RNA. Trace carry-over below that level is not in scope.

## Reward (0 to 1)
Each truly misattributed library scores 1 if it is flagged with the correct origin and 0.5 if it is flagged with the wrong origin. Reward = total score / (number of misattributed libraries + number of false flags). With no misattributed libraries, the reward is 1 for an empty list and 0 otherwise.
