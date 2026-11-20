# Derive CDISC ADaM analysis datasets from SDTM

You are a statistical programmer on a completed clinical trial (a 26-week study of a drug for Alzheimer's disease, with placebo, low-dose and high-dose arms). The trial data are already in CDISC SDTM format. Following the study's ADaM specification, derive two analysis datasets:
- **ADSL**: the subject-level analysis dataset, one record per subject;
- **ADAE**: the adverse-event analysis dataset, one record per subject per adverse event.

## Data (`/app/data`)
- `sdtm/*.csv`: the SDTM domains: DM, SUPPDM, EX, AE, SUPPAE, DS, SUPPDS, SV, VS, QS, MH, SC, CM and the trial design domains (TA, TE, TV, TI, TS, SE).
- `adam_specification.csv`: the study's ADaM variable specification for ADSL and ADAE. It gives each variable's label, type, origin, derivation text and allowed values. The `scored` column marks the variables your output is graded on. The specification is the sponsor's real document; as in practice, it may contain inconsistencies that a careful programmer has to resolve.

## Task
Write two files:
- `/app/output/adsl.csv`: one row per subject that belongs in ADSL. Include `USUBJID` and every scored ADSL variable.
- `/app/output/adae.csv`: one row per adverse event of the ADSL subjects. Include `USUBJID`, `AESEQ` and every scored ADAE variable.

Conventions:
- Dates may be given either as SAS dates (days since 1960-01-01) or as ISO `YYYY-MM-DD`.
- Leave a value empty where the specification says null.
- Flags use `Y`/`N`, or `Y` and empty, exactly as the specification describes.

## Scoring
Each scored variable is compared cell by cell with the study's official ADaM datasets:
- text after trimming and upper-casing;
- numbers within 0.05 or 0.5%;
- dates exactly.

Subjects or events missing from your output count as wrong. Reward = 0.6 × mean ADSL variable accuracy + 0.4 × mean ADAE variable accuracy. Pass: reward >= 0.90.
