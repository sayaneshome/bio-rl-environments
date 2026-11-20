# LLM judge specification (dbgap-judge-1.0)

This follows the LLM-as-a-Judge Handbook (ai-circle.org).

## Why a judge, and what it may decide
The deterministic code grader stays the primary score. It cannot tell when a model chose a **different but equally valid** set of variables, for example an identical copy in another table or a study's precomputed summary of the curator's raw readings. The judge rules on that one question, for pairs the code grader did not score as an exact match.

**Out of scope for the judge:**
- exact matches, which are scored by code;
- anything requiring individual-level data;
- whether the curator's choice is scientifically best. That is a question for human experts.

## Population
Every phenotype–cohort pair in v3 (role-scored, 197 pairs) where the model's answer is not identical to the curator key.

## Construct (one per decision)
If an analyst derived the phenotype from Set A, and separately from Set B, each implemented sensibly, would the two derivations give the same phenotype values for the same participants?

## Labels and actions
| Label | Observable condition | Action |
|---|---|---|
| EQUIVALENT | Same measurement construct, visit and participant groups. Differences are interchangeable copies or precomputed summaries. | Credit 1.0 |
| MINOR_DIFFERENCE | Same core measurement, visit and groups; differs in cleaning, screening, recoding support or record selection, so values change for a small minority | Credit 0.5 |
| NOT_EQUIVALENT | Different construct or definition, different visit or window, a participant group missing, or many values changed | Credit 0 |
| INSUFFICIENT_EVIDENCE | The metadata cannot decide it | needs_review (never a pass) |

## Evidence the judge sees
- The phenotype definition (description, type, units, codes).
- For each set: variable id, role, table name and description, variable name and description, coded values and n. All of this comes from the public catalog.

The model under evaluation supplies only variable IDs and roles. It never supplies free text, so there is no channel for instructions aimed at the judge. The curators' R code is **not** shown, because it would reveal which set is the reference.

## Bias controls
- **Blinding:** the sets are shown as "Set A" and "Set B". The judge is told neither is privileged. Model names and the source of each set are hidden.
- **Position:** every pair is judged in both orders (curator as A, then as B). If the two verdicts disagree, the pair goes to **needs_review**.
- **Self-preference:** the judge is Claude Opus 5.5 assessing Claude outputs. Identities are hidden. This risk is recorded as a known limitation until human calibration is done.

## Output and failure handling
- The judge must return a JSON array: `pair_id`, `label` (one of the four), `evidence` (variable IDs) and `reason` (40 words or fewer).
- Anything that fails to parse or validate is a **grader_error**, and timeouts are treated the same way. Neither is ever counted as a pass.
- Every call is logged in `logs/`: rubric version, judge model, prompt hash, raw output and parsed result.

## Validation before use (locked probe set, built from the key, never used to tune the prompt)
| Probe | Correct verdict |
|---|---|
| Identical to curator set | EQUIVALENT |
| Curator set with variables swapped for identical copies in other tables | EQUIVALENT |
| Curator set for a different phenotype, same cohort | NOT_EQUIVALENT |
| Age variables only | NOT_EQUIVALENT |
| Curator set minus correction and selection variables | MINOR_DIFFERENCE or NOT_EQUIVALENT |

**Reported:**
- accuracy;
- false-pass rate (EQUIVALENT given to a wrong answer), with a rule-of-three upper bound when it is zero;
- false-fail rate;
- abstention rate;
- order-flip rate;
- repeat agreement across two runs.

## Rollout stage
**Shadow.** Judge results are reported next to the code score and do not change it. To move to *assisted*:
1. Experts label the v3 failure pairs blind, without seeing the judge's verdict.
2. Compare the judge with the experts: confusion matrix, precision and recall for NOT_EQUIVALENT, false-pass rate with an interval, and Krippendorff's alpha.
3. Agree an acceptable false-pass limit in advance.

Rerun the locked probes after any change to the prompt, the model or the parser.
