# SAP section 8.2 (paraphrased excerpt): analysis windows, record selection and imputation

Study day = assessment date - date of first dose + 1 for assessments on or after the first dose (there is no day 0).

## ADAS-Cog (11) and CIBIC+
Assessments are assigned to analysis visits by study day (CIBIC+ has no baseline assessment):

| Analysis visit | AVISITN | Study days | Target day |
|---|---|---|---|
| Baseline | 0 | <= 1 | 1 |
| Week 8 | 8 | 2 to 84 | 56 |
| Week 16 | 16 | 85 to 140 | 112 |
| Week 24 | 24 | >= 141 | 168 |

If more than one assessment falls in a window, the one closest to the target day is used for analysis (ANL01FL = 'Y'). Missing Week 8, 16 and 24 values of the ADAS-Cog (11) total score and of the CIBIC+ score are imputed by last observation carried forward (DTYPE = 'LOCF'). Individual ADAS-Cog items are not imputed.

## NPI-X
Assessments are assigned to two-weekly analysis windows:

| Analysis visit | AVISITN | Study days | Target day |
|---|---|---|---|
| Baseline | 0 | <= 1 | 1 |
| Week 2 | 2 | 2 to 21 | 14 |
| Week 4 | 4 | 22 to 35 | 28 |
| Week 6 | 6 | 36 to 49 | 42 |
| Week 8 | 8 | 50 to 63 | 56 |
| Week 10 | 10 | 64 to 77 | 70 |
| Week 12 | 12 | 78 to 91 | 84 |
| Week 14 | 14 | 92 to 105 | 98 |
| Week 16 | 16 | 106 to 119 | 112 |
| Week 18 | 18 | 120 to 133 | 126 |
| Week 20 | 20 | 134 to 147 | 140 |
| Week 22 | 22 | 148 to 161 | 154 |
| Week 24 | 24 | 162 to 175 | 168 |
| Week 26 | 26 | >= 176 | 182 |
| Weeks 4-24 | 98 | 22 to 175 | 98 |

The NPI-X summary parameter is the mean of the total score over the Week 4 to Week 24 windows (AVISIT 'Weeks 4-24').
