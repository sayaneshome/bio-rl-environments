# Builders

Scripts that rebuild the 29-cohort dbGaP environment from public sources.

1. Download the public dbGaP data dictionaries and variable reports for each study into `data_raw/dd/<phs>.<version>/` (from https://ftp.ncbi.nlm.nih.gov/dbgap/studies/<phs>/<phs>.<version>/pheno_variable_summaries/).
2. Clone https://github.com/UW-GAC/topmed-dcc-harmonized-phenotypes into `data_raw/`.
3. Run `build_h3_units.py` → `label_roles.py` → `build_h3_env.py` → `pkg_h3.py`. Outputs go to `build/` (override with `OUT_DIR`).

`label_roles.py` calls the `claude` CLI to label each curator variable's role from the R harmonization code. `grade3.py` is the role-scored grader.

Answer keys are not committed to this repository, so that the benchmark stays usable for evaluation. They can be regenerated from the public TOPMed documentation with these scripts.
