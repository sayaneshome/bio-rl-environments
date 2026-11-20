# OHDSI phenotype concept sets

**Task:** for 80 clinical phenotypes, given the phenotype author's plain-language description, write the OMOP concept set that defines the cohort entry event. That means which concepts to include, whether to include their descendants, and which subtypes to exclude. The agent chooses from a catalog of 18,223 OMOP concepts.

**Ground truth:** the entry-event concept sets written by phenotype authors in the OHDSI Phenotype Library. All are condition-entry phenotypes with at least 3 concepts each (median 7); 40 of them include exclusions.

**Scoring:** per phenotype, 0.6 × overlap of included concepts + 0.2 × overlap of excluded concepts + 0.2 × agreement on the descendant flag. The pass mark of 0.70 was fixed before any model run.

| Run | Reward | Included | Excluded | Descendants |
|---|---|---|---|---|
| Name-match baseline | 0.212 | 0.09 | 0.50 | 0.29 |
| Claude Opus 5.5 (blind) | **0.491** | 0.36 | 0.53 | 0.84 |
| Claude Fable 5.2 (blind) | **0.503** | 0.39 | 0.53 | 0.83 |

**Finding:** both models fail. They get the descendant logic mostly right but agree with the experts on only about 37% of the concepts to include.

**Caveat:** the catalog has no vocabulary hierarchy, so some differences may be equivalent sets, for example listing child concepts instead of a parent with descendants. An LLM judge or expert review should separate genuine errors from equivalent choices, as was done for the dbGaP benchmark.

Data: OHDSI PhenotypeLibrary (Apache-2.0). The answer key is not included.
