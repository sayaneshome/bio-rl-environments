# Outcome-based reward for OHDSI concept sets

**Why.** Scoring by code overlap alone penalises answers that differ from the expert's in codes that are almost never recorded, even when they would select the same patients. What matters for a phenotype is the cohort it selects, so the default reward now measures that, in the spirit of PheValuator and cohort-diagnostics comparisons.

**Reward (default, `outcome`).**
1. Expand both concept sets over the same fixed OMOP hierarchy.
2. In a synthetic population, the cohort of a set is every person with at least one occurrence of one of its codes. Exclusions act at the code level, as in ATLAS concept sets.
3. Reward = 0.5 × person-level Jaccard of the agent's and the expert's cohorts + 0.25 × code-set Jaccard + 0.25 × record-weighted code Jaccard. The returned dict also carries cohort sensitivity, cohort PPV and the cohort sizes.

The old reward is still available with `ep["reward_mode"] = "codes"` or `OHDSI_REWARD=codes`; the instruction text follows the mode.

**The synthetic population** is built by `rl/builders/build_ohdsi_cdm.py`, deterministic with seed 20261206. It is stored in `keys/synthetic_cdm.npz` (3 MB, 273,650 persons, 1.49 M person–code rows). It is built from the expert sets, including test keys, so it is private grader data and is never copied into a workspace.

It contains three groups of people:
- **Background (150,000 people).** Each person has 1 + Poisson(4) condition codes, drawn from the whole Condition vocabulary in proportion to the OHDSI network record counts.
- **True cases (400 per phenotype, 227 phenotypes).** Each case has:
  - 1 + Poisson(1) codes from the expert expanded set, drawn by record count, so rare leaf codes are rare;
  - a 40% chance of a nonspecific parent code, meaning the closest ancestor outside the expert set;
  - a 15% chance of a look-alike sibling code, meaning a descendant of that parent outside the set (miscoding or a related condition);
  - a 15% chance of a code from another phenotype (comorbidity);
  - background codes, as above.
- **Look-alikes (150 per phenotype).** Each person carries one or more near-miss codes (siblings or the nonspecific parent) and never an expert code. These are the false positives that an over-broad set picks up.

**Assumptions and limits. This is a model, not real data.**
- Coding frequencies come from the network-wide record counts, not from the coding patterns of real patients with each condition.
- Co-coding rates (40%, 15%, 15%) are chosen by hand and are not estimated.
- There is no time dimension, no visits, no observation periods and no inclusion rules. The cohort is "at least one code ever".
- The "expert cohort" is defined by the expert set itself, so the key stays the reference. The outcome reward forgives disagreements that do not change who is selected; it does not fix errors in the key.
- With real patient-level data (for example a Synpuf or Eunomia CDM, or partner data), `cohort()` can be pointed at real `condition_occurrence` rows unchanged.
