# Calibration summary

Threshold for a pass: reward >= 0.9. SE is clustered by base episode. pass@k and pass^k use k = fewest attempts per episode (blank when k = 1). Learnable = share of episodes with mean reward in (0.1, 0.9). Mixed = share with both passes and fails across attempts.

Sources: 7 run files.

| Env | Split | Model | Episodes (k) | Mean ± SE | Easy | Medium | Hard | pass@1 | pass@k | pass^k | Learnable | Mixed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cdisc_adam | base | fable | 35 (3) | 0.98 ± 0.01 | 1.00 | 1.00 | 0.98 | 0.94 | 1.00 | 0.89 | 0.09 | 0.11 |
| cdisc_adam | base | haiku | 35 (3) | 0.97 ± 0.01 | 1.00 | 0.99 | 0.96 | 0.86 | 0.91 | 0.77 | 0.11 | 0.14 |
| cdisc_adam | base | opus | 35 (3) | 0.95 ± 0.02 | 1.00 | 1.00 | 0.94 | 0.82 | 0.86 | 0.80 | 0.20 | 0.06 |
| cdisc_adam | base | sonnet | 35 (3) | 0.96 ± 0.01 | 1.00 | 1.00 | 0.95 | 0.88 | 0.94 | 0.80 | 0.14 | 0.14 |
| clinvar_reclassification | base | fable | 40 (3) | 0.69 ± 0.04 | 0.68 | 0.71 | 0.67 | 0.20 | 0.25 | 0.17 | 0.82 | 0.07 |
| clinvar_reclassification | base | haiku | 40 (3) | 0.36 ± 0.03 | 0.47 | 0.38 | 0.23 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 |
| clinvar_reclassification | base | opus | 40 (3) | 0.51 ± 0.04 | 0.58 | 0.59 | 0.37 | 0.17 | 0.20 | 0.15 | 0.85 | 0.05 |
| clinvar_reclassification | base | sonnet | 40 (3) | 0.74 ± 0.03 | 0.75 | 0.79 | 0.67 | 0.34 | 0.40 | 0.30 | 0.70 | 0.10 |
| dbgap_harmonization | base | fable | 40 (3) | 0.80 ± 0.04 | 0.95 | 0.84 | 0.61 | 0.51 | 0.53 | 0.50 | 0.50 | 0.03 |
| dbgap_harmonization | base | haiku | 40 (3) | 0.60 ± 0.05 | 0.83 | 0.53 | 0.46 | 0.31 | 0.45 | 0.23 | 0.70 | 0.23 |
| dbgap_harmonization | base | opus | 40 (3) | 0.76 ± 0.04 | 0.89 | 0.82 | 0.59 | 0.48 | 0.50 | 0.47 | 0.50 | 0.03 |
| dbgap_harmonization | base | sonnet | 40 (3) | 0.79 ± 0.04 | 0.90 | 0.85 | 0.61 | 0.47 | 0.50 | 0.42 | 0.57 | 0.07 |
| gtex_confounded_de | base | haiku | 40 (3) | 0.37 ± 0.04 | 0.49 | 0.40 | 0.20 | 0.07 | 0.20 | 0.00 | 0.72 | 0.20 |
| gtex_confounded_de | base | opus | 40 (3) | 0.83 ± 0.02 | 0.88 | 0.81 | 0.80 | 0.44 | 0.62 | 0.25 | 0.65 | 0.38 |
| gtex_confounded_de | base | sonnet | 40 (3) | 0.90 ± 0.01 | 0.92 | 0.91 | 0.88 | 0.60 | 0.80 | 0.42 | 0.45 | 0.38 |
| gtex_contamination | base | haiku | 40 (3) | 0.67 ± 0.02 | 0.69 | 0.63 | 0.69 | 0.04 | 0.10 | 0.00 | 1.00 | 0.10 |
| gtex_contamination | base | opus | 40 (3) | 0.85 ± 0.01 | 0.85 | 0.83 | 0.87 | 0.34 | 0.65 | 0.07 | 0.70 | 0.57 |
| gtex_contamination | base | sonnet | 40 (3) | 0.86 ± 0.01 | 0.86 | 0.81 | 0.90 | 0.37 | 0.57 | 0.20 | 0.75 | 0.38 |
| gtex_provenance | base | haiku | 40 (3) | 0.81 ± 0.03 | 0.87 | 0.85 | 0.72 | 0.51 | 0.70 | 0.33 | 0.55 | 0.38 |
| gtex_provenance | base | opus | 40 (3) | 0.87 ± 0.02 | 0.93 | 0.88 | 0.80 | 0.57 | 0.80 | 0.28 | 0.45 | 0.53 |
| gtex_provenance | base | sonnet | 40 (3) | 0.89 ± 0.02 | 0.96 | 0.92 | 0.80 | 0.64 | 0.78 | 0.50 | 0.40 | 0.28 |
| ohdsi_phenotypes | base | fable | 40 (2) | 0.78 ± 0.04 | 0.94 | 0.79 | 0.61 | 0.55 | 0.60 | 0.51 | 0.42 | 0.10 |
| ohdsi_phenotypes | base | haiku | 40 (3) | 0.76 ± 0.05 | 0.94 | 0.72 | 0.60 | 0.52 | 0.55 | 0.47 | 0.47 | 0.07 |
| ohdsi_phenotypes | base | opus | 40 (3) | 0.78 ± 0.04 | 0.94 | 0.70 | 0.66 | 0.48 | 0.53 | 0.45 | 0.45 | 0.07 |
| ohdsi_phenotypes | base | sonnet | 40 (3) | 0.77 ± 0.05 | 0.94 | 0.75 | 0.62 | 0.53 | 0.53 | 0.53 | 0.42 | 0.00 |
