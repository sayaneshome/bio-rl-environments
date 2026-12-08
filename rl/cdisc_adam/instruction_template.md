# Derive CDISC ADaM variables from SDTM

You are a statistical programmer on a completed clinical trial: a 26-week, double-blind study of xanomeline transdermal patches for mild to moderate Alzheimer's disease, with placebo, low-dose (54 mg) and high-dose (81 mg) arms. The trial data are in CDISC SDTM format. Following the study's ADaM specification and statistical analysis plan (SAP), derive the {N_TARGETS} analysis variable(s) listed below.

## Data (`data/`)
- `sdtm/*.csv`: the SDTM domains: DM, SUPPDM, EX, AE, SUPPAE, DS, SUPPDS, SV, VS, LB, QS, MH, SC, CM and the trial design domains (TA, TE, TV, TI, TS, SE).
- `adam_specification.csv`: the study's ADaM specification for ADSL, ADAE and the BDS datasets (ADVS, ADLBC, ADLBH, ADQSADAS, ADQSCIBC, ADQSNPIX, ADTTE): each variable's label, type, origin, derivation text and allowed values, plus parameter-level rows where the derivation depends on PARAMCD. It is the sponsor's real document. As in practice, some derivations are blank or inconsistent, and a careful programmer has to resolve them. Variables you are not asked for may still be needed as intermediate steps (for example ADSL variables in a BDS dataset).
- `sap_site_pooling.md`: the SAP's site-pooling rule, with randomized counts by site.
- `sap_analysis_windows.md`: the SAP's analysis visit windows, record selection and imputation rules for the efficacy datasets.
- `datasets.json`: each dataset's output file name and record key.
{NOTES}
## Task
Write:
{OUTPUTS}

Also write `output/derive.py`: a Python script that, run from this folder with `python output/derive.py` and no network access, reads `data/` and writes the same CSV file(s). The reward is multiplied by 1.0 if the script reproduces your submitted file(s), 0.5 if it runs but its output differs, and 0 if it is missing or fails. pandas and numpy are available.

Conventions:
- Rows are matched on the record key, so key columns must be filled exactly. Numeric keys (AESEQ, VSSEQ, VISITNUM, AVISITN) are compared as numbers; a missing key value is an empty cell.
- Dates may be given either as SAS dates (days since 1960-01-01) or as ISO `YYYY-MM-DD`.
- Leave a value empty where the specification says null.
- Flags use `Y`/`N`, or `Y` and empty, exactly as the specification describes.
- Other columns in your file are ignored.

## Scoring
Each target variable is compared cell by cell with the study's official ADaM datasets: text after trimming and upper-casing, numbers within 0.05 or 0.5%, dates exactly. Accuracy is balanced across the variable's distinct values (and between empty and filled cells) and corrected for chance, so a constant column scores 0. Records missing from your file count as wrong, and rows that do not belong in the dataset lower the score. Reward = mean over target variables, from 0 to 1, times the `derive.py` factor.
