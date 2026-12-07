# Write the OHDSI concept set for: {NAME}

You are building a computable phenotype for an OMOP Common Data Model network. Write the **concept set expression that defines the cohort's entry event**: the condition codes whose occurrence starts a person's episode of this phenotype.

A concept set expression is a list of OMOP standard concepts, each with two flags:
- `includeDescendants`: also include every descendant of the concept in the vocabulary hierarchy;
- `isExcluded`: remove the concept (and its descendants, if flagged) from the set. Use this to carve out subtypes that do not belong.

## Files
- `data/phenotype.json`: the phenotype's name and its author's plain-language logic.
- `data/vocab_concepts.tsv.gz`, `data/vocab_ancestry.tsv.gz`: a subset of the OMOP vocabulary with its hierarchy, and how often each concept is recorded across the OHDSI network.
- `vocab.py`: a browser for that vocabulary. `python vocab.py search "asthma" --domain Condition`, `show`, `parents`, `children`, `descendants`, and `python vocab.py expand output/answer.json` to see exactly which codes your expression selects.

## Output
Write `output/answer.json`:
```json
{"items": [{"concept_id": 317009, "includeDescendants": true, "isExcluded": false}]}
```

## Reward (0 to 1)
Both your expression and the one expert phenotype authors wrote are expanded over the same hierarchy into the full set of codes they select. Reward = 0.5 × overlap of the code sets (shared / union) + 0.5 × the same overlap weighted by how often each code is recorded in real data. Equivalent expressions score the same.
