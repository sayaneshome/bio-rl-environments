# Calibration summary

Threshold for a pass: reward >= 0.9. SE is clustered by base episode. pass@k and pass^k use k = fewest attempts per episode (blank when k = 1). Learnable = share of episodes with mean reward in (0.1, 0.9). Mixed = share with both passes and fails across attempts.

Sources: 23 run files.

| Env | Split | Model | Episodes (k) | Mean ± SE | Easy | Medium | Hard | pass@1 | pass@k | pass^k | Learnable | Mixed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cdisc_adam | base | haiku | 20 (1) | 0.99 ± 0.00 | 1.00 | 1.00 | 0.99 | 1.00 |  |  | 0.00 |  |
| cdisc_adam | base | opus | 20 (1) | 0.99 ± 0.00 | 1.00 | 1.00 | 0.99 | 1.00 |  |  | 0.00 |  |
| cdisc_adam | variants | opus | 12 (1) | 1.00 ± 0.00 | 1.00 | 1.00 | 0.99 | 1.00 |  |  | 0.00 |  |
| clinvar_reclassification | base | haiku | 12 (1) | 0.88 ± 0.06 | 0.99 | 0.86 | 0.79 | 0.75 |  |  | 0.25 |  |
| clinvar_reclassification | base | opus | 12 (1) | 0.95 ± 0.03 | 1.00 | 0.87 | 0.99 | 0.92 |  |  | 0.08 |  |
| dbgap_harmonization | base | haiku | 24 (1) | 0.66 ± 0.06 | 0.84 | 0.55 | 0.60 | 0.29 |  |  | 0.67 |  |
| dbgap_harmonization | base | opus | 24 (1) | 0.72 ± 0.06 | 0.84 | 0.79 | 0.52 | 0.42 |  |  | 0.54 |  |
| dbgap_harmonization | base (no data) | haiku | 3 (1) | 0.00 ± 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |  |  | 0.00 |  |
| dbgap_harmonization | variants | haiku | 24 (1) | 0.66 ± 0.06 | 0.92 | 0.51 | 0.56 | 0.29 |  |  | 0.58 |  |
| dbgap_harmonization | variants | opus | 24 (1) | 0.79 ± 0.05 | 0.96 | 0.84 | 0.56 | 0.46 |  |  | 0.54 |  |
| gtex_confounded_de | base | haiku | 8 (1) | 0.41 ± 0.10 | 0.60 | 0.23 | 0.39 | 0.12 |  |  | 0.88 |  |
| gtex_confounded_de | base | opus | 8 (1) | 0.93 ± 0.01 | 0.96 | 0.93 | 0.90 | 0.75 |  |  | 0.25 |  |
| gtex_contamination | base | haiku | 8 (1) | 0.80 ± 0.03 | 0.80 | 0.81 | 0.80 | 0.12 |  |  | 0.88 |  |
| gtex_contamination | base | opus | 8 (1) | 0.88 ± 0.01 | 0.88 | 0.85 | 0.89 | 0.38 |  |  | 0.62 |  |
| gtex_provenance | base | haiku | 8 (1) | 0.75 ± 0.13 | 0.50 | 0.90 | 0.89 | 0.50 |  |  | 0.38 |  |
| gtex_provenance | base | opus | 8 (1) | 0.97 ± 0.03 | 1.00 | 0.86 | 1.00 | 0.88 |  |  | 0.12 |  |
| ohdsi_phenotypes | base | haiku | 24 (1) | 0.72 ± 0.07 | 0.91 | 0.70 | 0.56 | 0.46 |  |  | 0.50 |  |
| ohdsi_phenotypes | base | opus | 24 (1) | 0.74 ± 0.06 | 0.93 | 0.65 | 0.63 | 0.50 |  |  | 0.46 |  |
| ohdsi_phenotypes | base (no data) | haiku | 3 (1) | 0.33 ± 0.33 | 1.00 | 0.00 | 0.00 | 0.33 |  |  | 0.00 |  |
| ohdsi_phenotypes | variants | haiku | 24 (1) | 0.70 ± 0.07 | 0.89 | 0.68 | 0.53 | 0.42 |  |  | 0.54 |  |
| ohdsi_phenotypes | variants | opus | 24 (1) | 0.72 ± 0.06 | 0.93 | 0.62 | 0.59 | 0.46 |  |  | 0.50 |  |
