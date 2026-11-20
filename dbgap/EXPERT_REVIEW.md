# Expert review plan

The curator key is one valid answer. Before calling any item "hard", independent experts check two things:
- that the key and role labels are right;
- whether each model answer that disagrees with the key is genuinely wrong or an equally valid alternative.

## Reviewers
- **Two primary reviewers.** Epidemiologists or biostatisticians who have harmonized NHLBI cohort data (ARIC, Framingham, MESA, CHS, WHI or similar), read dbGaP dictionaries fluently and know adjudicated cardiovascular event definitions.
- **One senior adjudicator** with 10+ years in cohort epidemiology.
- **Screening:** a 6-item test (2 basic, 3 judgement calls, 1 where the dictionary cannot answer the question). The pass mark is 5 of 6.
- **Conflict rule:** people who authored the TOPMed harmonization are advisers, not reviewers.

## What they review
1. **Key check:** 40 curator units, covering every cohort at least once. Do the role labels match how the curators' code uses each variable?
2. **Model failures:** every pair where a model scored below 0.5. Each AI answer gets a verdict:
   - **GENUINE:** wrong or clearly inferior;
   - **EQUIVALENT:** same phenotype from valid variables;
   - **DEBATABLE:** both defensible;
   - **KEY ERROR:** the curator key looks wrong.

## How
1. **Calibrate.** A one-hour session with 5 practice rows; then freeze the written guideline.
2. **Review independently.** Reviewers see AI answers as "answer 1/2" in random order, with no model names or scores. No AI tools.
3. **Measure agreement.** Krippendorff's alpha, aiming for at least 0.80 (0.667 minimum), plus raw agreement.
4. **Adjudicate.** The senior reviewer settles every disagreement with a reason code. Initial labels are kept.

## What happens next
- KEY ERROR → the key is fixed.
- EQUIVALENT → the answer becomes an accepted alternative in the grader.
- DEBATABLE → the pair stays in the training gym only.
- GENUINE → the pair joins the hard benchmark, scored pass/fail.

Pass rules for the hard set, including separate tests for supporting variables and event phenotypes, are fixed before any new model run. Results are then reported with bootstrap confidence intervals and pass^k over 3 attempts per model.
