# Derive one phenotype in the {COHORT} cohort

A consortium is pooling cohort studies from dbGaP. Your job: work out exactly which variables in **{COHORT}** are needed to derive the phenotype **`{CONCEPT}`**, and what each variable is for. You have the cohort's public data dictionary and variable summaries, but no individual-level data.

## Files
- `data/concept.json`: the phenotype's definition, data type, units or codes, and whether an age-at-measurement variable is required.
- `data/{COHORT}_variables.tsv.gz`: every variable in the cohort's public dbGaP release, with its table, description, coded values and summary statistics (`n`, `nulls`, `mean`, `min`, `max`, `value_counts`, ...).
- `search_catalog.py`: a helper. `python search_catalog.py "smok" --limit 30`, or `python search_catalog.py --show phv00012345`.

## Roles
- `measurement`: its values determine the phenotype value (directly, by arithmetic or recoding, or as a gating question whose answer sets the value).
- `modifier`: corrects or screens values without supplying them (correction terms, plausibility checks, exclusion flags).
- `selector`: picks which records, sub-cohort, visit or exam are used (cohort identifiers, visit type, membership flags), without entering the value.
- `age`: age at measurement, or the timing variables needed to compute it.

Cover every participant group with data (sub-cohorts, arms, ancestry groups) at the visit appropriate to the phenotype. If the phenotype is the same constant for everyone by study design, set `"constant": true` and list no measurement variables.

## Output
Write `output/answer.json`:
```json
{"constant": false, "variables": [{"id": "phv00000001", "role": "measurement"}, {"id": "phv00000002", "role": "age"}]}
```

## Reward (0 to 1)
Compared with the derivation expert curators implemented: age 0.2, measurement 0.5 (half same source tables, half same variables), supporting modifier + selector variables 0.3. If the curators used no supporting variables: 0.25 age + 0.75 measurement, and listing supporting variables costs 0.1.
