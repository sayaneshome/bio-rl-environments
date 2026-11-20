import os
E=os.environ.get("OUT_DIR","build/dbgap-harmonization-roles")
open(f"{E}/instruction.md","w").write('''# Phenotype derivation plans across 29 cohort studies

A consortium is pooling 29 cohort studies held in dbGaP. For each target phenotype, an analyst must work out exactly which study variables are needed to derive it in each cohort, and what each one is for. You have the public dbGaP data dictionaries and variable summaries for every cohort, but no individual-level data.

The phenotypes are the ones that need judgement: race and ethnicity, smoking, medication use, fasting, sleep, and cardiovascular and venous-thrombosis events (prior history, incident events, deaths, follow-up start).

## Data (`/app/data`)
- `target_concepts.json`: 26 phenotypes, each with its definition, data type, units or codes, whether an age-at-measurement variable is required, and the cohorts to map (197 pairs in total).
- `catalogs/<COHORT>_variables.tsv.gz`: every variable in that cohort's public dbGaP release. Columns:
  - `variable_id` (dbGaP phv accession), `variable_name`, `description`, `type`, `units`, `coded_values`, `comment`;
  - the table it sits in: `table_id`, `table_name`, `table_description`;
  - summary statistics: `n`, `nulls`, `mean`, `sd`, `median`, `min`, `max`, `value_counts`.

## Task
For every (phenotype, cohort) pair, list each variable you would use and give it one role:
- `measurement`: its values determine the phenotype value (directly, by arithmetic or recoding, or as a gating question whose answer sets the value).
- `modifier`: corrects or screens values without supplying them (e.g. correction terms, plausibility or contradiction checks, exclusion flags).
- `selector`: picks which records, sub-cohort, visit or exam are used (e.g. cohort identifiers, visit type, membership flags), without entering the value.
- `age`: age at measurement, or the timing variables needed to compute it.

If, for a cohort, the phenotype is the same constant for every participant by study design, set `"constant": true` and list no measurement variables (age variables may still be needed).

Cover every participant group that has data (sub-cohorts, recruitment arms, ancestry groups), at the visit appropriate to the phenotype.

Write `/app/output/harmonization.json`:
```json
{"mappings": [
  {"concept": "current_smoker_baseline_1", "cohort": "FHS", "constant": false,
   "variables": [{"id": "phv00000001", "role": "measurement"}, {"id": "phv00000002", "role": "age"}]}
]}
```

## Scoring
Each pair is compared with the derivation expert curators actually implemented:
- **Age (0.2):** your age variables match (an age variable from the same visit population is accepted).
- **Measurement (0.5):** half for using the same source tables, half for the same variables. For constant-by-design pairs, you get full credit only if you say so.
- **Supporting (0.3):** overlap between your `modifier` + `selector` variables and the curators'. Where the curators used none, the weights become 0.25 age + 0.75 measurement, and listing supporting variables costs 0.1.

Reward = mean over 197 pairs. Pass: reward >= 0.70.
''')
g=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"grade3.py")).read()
open(f"{E}/tests/test_outputs.py","w").write(g+'''
import pathlib
HERE=pathlib.Path(__file__).parent
DATA=os.environ.get("DATA",str(HERE.parent/"environment/data")); OUT=os.environ.get("OUTPUT","/app/output/harmonization.json")
def test_reward():
    df=evaluate(DATA,HERE/"hidden/key.json",OUT); r=df.score.mean()
    print(f"age={df.age.mean():.3f} measurement={df.measurement.mean():.3f} supporting={df.supporting.mean():.3f}")
    print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.70
''')
open(f"{E}/run-tests.sh","w").write('#!/bin/bash\ncd "$(dirname "$0")"\npython3 -m pytest -q tests/test_outputs.py -rA\n'); os.chmod(f"{E}/run-tests.sh",0o755)
print("packaged")
