# Derive CDISC ADaM variables from SDTM

You are a statistical programmer on a completed clinical trial: a 26-week, double-blind study of xanomeline transdermal patches for mild to moderate Alzheimer's disease, with placebo, low-dose (54 mg) and high-dose (81 mg) arms. The trial data are in CDISC SDTM format. Following the study's ADaM specification, derive the {N_TARGETS} analysis variable(s) listed below.

## Data (`data/`)
- `sdtm/*.csv`: the SDTM domains: DM, SUPPDM, EX, AE, SUPPAE, DS, SUPPDS, SV, VS, QS, MH, SC, CM and the trial design domains (TA, TE, TV, TI, TS, SE).
- `adam_specification.csv`: the study's ADaM variable specification for ADSL and ADAE: each variable's label, type, origin, derivation text and allowed values. It is the sponsor's real document; as in practice, it may contain inconsistencies that a careful programmer has to resolve. Variables you are not asked for may still be needed as intermediate steps.
- `sap_site_pooling.md`: the statistical analysis plan's site-pooling rule, with randomized counts by site.

## Task
Write:
{OUTPUTS}

Conventions:
- Dates may be given either as SAS dates (days since 1960-01-01) or as ISO `YYYY-MM-DD`.
- Leave a value empty where the specification says null.
- Flags use `Y`/`N`, or `Y` and empty, exactly as the specification describes.
- Other columns in your file are ignored.

## Scoring
Each target variable is compared cell by cell with the study's official ADaM datasets: text after trimming and upper-casing, numbers within 0.05 or 0.5%, dates exactly. Accuracy is balanced across the variable's distinct values (and between empty and filled cells), so a constant column scores poorly. Subjects or events missing from your file count as wrong, and rows that do not belong in the dataset lower the score. Reward = mean over target variables, from 0 to 1.
