# Phenotype harmonization across five cardiovascular cohorts

A consortium is pooling five US cohort studies held in dbGaP: ARIC, CARDIA, CHS, JHS and MESA. For each target phenotype, an analyst must find the study variables needed to derive it in each cohort. You have the public dbGaP data dictionaries and variable summaries for every cohort, but no individual-level data.

## Data (`/app/data`)
- `target_concepts.json`: 12 target phenotypes. Each has a definition, data type, units or codes, whether an age-at-measurement variable is required, and the cohorts to map.
- `catalogs/<COHORT>_variables.tsv.gz`: every variable in that cohort's public dbGaP release. Columns:
  - `variable_id` (dbGaP phv accession), `variable_name`, `description`, `type`, `units`, `coded_values`, `comment`;
  - the table it sits in: `table_id`, `table_name`, `table_description`;
  - summary statistics: `n`, `nulls`, `mean`, `sd`, `median`, `min`, `max`, `value_counts`.

## Task
For every (phenotype, cohort) pair listed in `target_concepts.json`, list every dbGaP variable you would use to derive the phenotype for that cohort's participants:
- the measurement variable(s), plus any variables needed to recode, combine, convert or quality-check it;
- the age-at-measurement variable when `requires_age_at_measurement` is true;
- for cohorts with several recruitment arms or exams, what is needed to cover all participants at the relevant visit.

Write `/app/output/harmonization.json`:
```json
{"mappings": [
  {"concept": "bp_systolic_1", "cohort": "ARIC", "variables": ["phv00000001", "phv00000002"]}
]}
```

## Scoring
Each pair is compared with the variable set expert curators used. Score per pair = 0.25 × age variable correct (an age variable from the same visit population is accepted) + 0.50 × overlap of source tables + 0.25 × overlap of exact variables (overlap = shared / union). Reward = mean over the 49 pairs. Pass: reward >= 0.70.
