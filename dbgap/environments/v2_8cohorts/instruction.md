# Phenotype harmonization across eight cohort studies

A consortium is pooling eight US cohort studies held in dbGaP: ARIC, CARDIA, CHS, FHS (Framingham), HCHS_SOL, JHS, MESA and WHI. For each target phenotype, an analyst must find the study variables needed to derive it in each cohort. You have the public dbGaP data dictionaries and variable summaries for every cohort, but no individual-level data.

## Data (`/app/data`)
- `target_concepts.json`: 61 target phenotypes. Each has a definition, data type, units or codes, whether an age-at-measurement variable is required, and the cohorts to map.
- `catalogs/<COHORT>_variables.tsv.gz`: every variable in that cohort's public dbGaP release. Columns:
  - `variable_id` (dbGaP phv accession), `variable_name`, `description`, `type`, `units`, `coded_values`, `comment`;
  - the table it sits in: `table_id`, `table_name`, `table_description`;
  - summary statistics: `n`, `nulls`, `mean`, `sd`, `median`, `min`, `max`, `value_counts`.

## Task
For every (phenotype, cohort) pair in `target_concepts.json`, list every dbGaP variable you would use to derive the phenotype for that cohort's participants:
- the measurement variable(s), plus any variables needed to recode, combine, convert, exclude or quality-check;
- the age-at-measurement variable(s) when `requires_age_at_measurement` is true;
- coverage of all participant groups. FHS has several cohorts (Original, Offspring, Omni 1, Omni 2, Generation 3, New Offspring Spouse); MESA and WHI have several recruitment arms. Include what is needed for every group that has data, at the visit appropriate to the phenotype ("baseline" = that group's first exam with the measurement; "prior" = history before baseline).

Write `/app/output/harmonization.json`:
```json
{"mappings": [
  {"concept": "bp_systolic_1", "cohort": "FHS", "variables": ["phv00000001", "phv00000002"]}
]}
```

## Scoring
Each pair is compared with the variable set expert curators used. Score per pair = 0.25 × age variable correct (an age variable from the same visit population is accepted) + 0.50 × overlap of source tables + 0.25 × overlap of exact variables (overlap = shared / union). Reward = mean over the 298 pairs. Pass: reward >= 0.70.
