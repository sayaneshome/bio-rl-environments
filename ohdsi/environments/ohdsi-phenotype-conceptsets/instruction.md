# Write OHDSI concept sets for clinical phenotypes

You are building computable phenotypes for an OMOP Common Data Model network. For each phenotype below, write the **concept set expression that defines the cohort's entry event**: the diagnosis codes whose occurrence starts a person's episode.

A concept set expression is a list of OMOP standard concepts. Each concept has two flags:
- `includeDescendants`: whether all of the concept's descendants in the vocabulary hierarchy are included too;
- `isExcluded`: whether the concept (and its descendants, if flagged) is removed from the set. Use this to carve out subtypes that do not belong.

## Data (`/app/data`)
- `phenotypes.tsv`: 80 phenotypes (`phenotype_id`, `name`, `description`). The description is the phenotype author's plain-language logic.
- `concept_catalog.tsv.gz`: 18,223 OMOP concepts (`concept_id`, `concept_name`, `domain_id`, `vocabulary_id`, `concept_class_id`, `concept_code`, `standard_concept`) to choose from. The catalog contains no hierarchy, so decide descendant inclusion from clinical knowledge of the vocabulary (mostly SNOMED CT).

## Task
Write `/app/output/concept_sets.json`:
```json
{"phenotypes": [
  {"phenotype_id": "P001",
   "items": [{"concept_id": 123, "includeDescendants": true, "isExcluded": false}]}
]}
```
Use only concept IDs from the catalog. Cover every phenotype.

## Scoring
Each phenotype is compared with the concept set expert phenotype authors actually wrote:
- 0.6 × overlap of included concepts;
- 0.2 × overlap of excluded concepts (full marks if neither you nor the experts exclude anything);
- 0.2 × agreement on `includeDescendants` for the concepts you matched.

Overlap = shared / union. Reward = mean over 80 phenotypes. Pass: reward >= 0.70.
