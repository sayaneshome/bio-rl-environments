# CDISC ADaM derivation (SDTM → ADSL + ADAE)

**Task:** acting as the statistical programmer on a completed Alzheimer's trial (the CDISC pilot study), derive the subject-level (ADSL) and adverse-event (ADAE) analysis datasets from the SDTM domains, following the sponsor's real ADaM specification. The specification includes its known inconsistencies, such as a wrong BMI formula and mismatched group labels.

**Ground truth:** the official pilot ADSL (254 subjects) and ADAE (1,191 events). 35 derived ADSL variables and 18 derived ADAE variables are scored cell by cell.

**Scoring:** 0.6 × ADSL accuracy + 0.4 × ADAE accuracy. The pass mark of 0.90 was fixed before any model run.

| Run | Reward | ADSL | ADAE |
|---|---|---|---|
| Naive copy-from-DM | 0.303 | 0.359 | 0.219 |
| Claude Opus 5.5 (blind) | **0.983** | 0.971 | 1.000 |
| Claude Fable 5.2 (blind) | **0.999** | 0.998 | 1.000 |

**Finding:** both models solve it in about 2 minutes, and each correctly resolved the specification errors. The pilot study is public and widely used, and Opus applied a site-pooling rule found in the pilot's analysis plan but not in the specification. That indicates prior familiarity with this exact study, so the task works as a training gym rather than a hard benchmark. A private or newly built trial would be needed for a hard version.

Data: CDISC pilot study CDISCPILOT01 (via github.com/phuse-org/phuse-scripts). The answer key is not included.
