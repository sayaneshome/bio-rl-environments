# The 29 cohorts: how they differ

The benchmark spans 29 dbGaP studies that differ in design, population and, above all, in **how their data are organised**. That organisation, not the disease area, decides how hard harmonization is. Large cohorts with decades of exams, sub-cohorts and hundreds of tables are where every Claude model struggles. Small single-table studies are mostly solved.

## Three kinds of cohort

| Kind | Cohorts | Benchmark pairs | Median catalog size | Curator variables per pair | Opus | Fable | Sonnet | Haiku |
|---|---|---|---|---|---|---|---|---|
| A. Large multi-exam cohort | 7 | 106 | 14,901 variables in 99 tables | 5.1 | 0.58 | 0.61 | 0.43 | 0.22 |
| B. Focused genetic-epidemiology study | 14 | 77 | 67 variables in 5 tables | 2.7 | 0.85 | 0.84 | 0.84 | 0.70 |
| C. Small case series / registry | 8 | 14 | 38 variables in 5 tables | 1.1 | 0.96 | 0.96 | 0.96 | 0.96 |

Scores are the mean code score per cohort, averaged across cohorts in each group (blind runs, one attempt per model).

- **A. Large multi-exam cohorts:** ARIC, CARDIA, CHS, FHS, JHS, MESA, WHI. Each has thousands of variables across dozens to hundreds of tables, repeated exams, and often several recruitment arms or sub-cohorts. The right variable must come from the right exam, and every participant group must be covered. Framingham is the hardest (mean 0.34 across models): 63,606 variables in 469 tables, six sub-cohorts, and the curators used 12.6 variables per pair.
- **B. Focused genetic-epidemiology studies:** HCHS/SOL, COPDGene, GENOA, CFS, Amish, HVH, the Mayo VTE studies, GeneSTAR, SAS, CRA, BAGS, GALA II, WGHS. These have compact phenotype tables, usually one baseline visit, and a few hundred variables or fewer. Models mostly succeed (around 0.8). Errors come from design facts, such as GENOA's separate ancestry arms or HCHS/SOL having no race variable.
- **C. Small case series and registries:** atrial fibrillation registries and biobank samples (CCAF, MGH, Partners, VAFAR, VU), SAGE, DHS and GOLDN. Each has a handful of variables and 1–2 pairs, often constant-by-design phenotypes. They are essentially solved and test little beyond reading carefully.

## Every cohort

| Cohort | dbGaP study | Design | Variables | Tables | Pairs | Curator units merged | Curator variables per pair | Opus | Fable | Sonnet | Haiku |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **FHS** (A) | Framingham Cohort (phs000007) | Framingham, MA, multi-generation: Original (1948), Offspring, Omni 1, Gen 3, New Offspring Spouse, Omni 2 | 63,606 | 469 | 22 | 51 | 12.6 | 0.44 | 0.45 | 0.32 | 0.13 |
| **CARDIA** (A) | CARDIA Cohort (phs000285) | Black and White young adults (18–30 at entry) from 4 US cities; repeated exams since 1985–86 | 9,612 | 328 | 6 | 6 | 2.3 | 0.56 | 0.56 | 0.17 | 0.24 |
| **MESA** (A) | Multi-Ethnic Study of Atherosclerosis (MESA) Cohort (phs000209) | Four ethnic groups at 6 US sites, free of clinical CVD at entry (2000–02); plus Family and Air arms | 22,252 | 97 | 14 | 20 | 4.7 | 0.49 | 0.57 | 0.44 | 0.15 |
| **ARIC** (A) | Atherosclerosis Risk in Communities (ARIC) Cohort (phs000280) | Community-based, middle-aged adults from 4 US communities; repeated visits since 1987 | 19,741 | 311 | 14 | 14 | 3.4 | 0.60 | 0.64 | 0.52 | 0.04 |
| **WHI** (A) | Women's Health Initiative (phs000200) | Postmenopausal women 50–79; clinical trials plus observational study (1993–98), extension follow-up | 7,289 | 99 | 23 | 26 | 6.4 | 0.62 | 0.56 | 0.60 | 0.39 |
| **JHS** (A) | Jackson Heart Study (JHS) Cohort (phs000286) | African American adults in Jackson, MS; baseline 2000–04 | 4,370 | 74 | 11 | 11 | 3.6 | 0.69 | 0.73 | 0.27 | 0.45 |
| **CHS** (A) | Cardiovascular Health Study (CHS) Cohort (phs000287) | Adults 65+; original cohort 1989–90 plus an African American cohort added in year 5 | 14,901 | 70 | 16 | 18 | 2.8 | 0.69 | 0.74 | 0.68 | 0.11 |
| **GALAII** (B) | Genes-Environments and Admixture in Latino Asthmatics (GALA II) Study (phs001180) | Latino youth with and without asthma | 32 | 5 | 3 | 3 | 1.3 | 0.63 | 0.47 | 0.47 | 0.47 |
| **CRA** (B) | NHLBI TOPMed: The Genetic Epidemiology of Asthma in Costa Rica (phs000988) | Asthma families in Costa Rica | 39 | 5 | 4 | 4 | 2.8 | 0.73 | 0.60 | 0.73 | 0.48 |
| **SAS** (B) | Genome-wide Association Study of Adiposity in Samoans (phs000914) | Samoan adults (adiposity study) | 182 | 4 | 4 | 4 | 2.0 | 0.77 | 0.77 | 0.81 | 0.67 |
| **BAGS** (B) | NHLBI TOPMed: The Genetics and Epidemiology of Asthma in Barbados (phs001143) | Asthma families in Barbados | 54 | 5 | 3 | 3 | 2.7 | 0.80 | 0.75 | 0.75 | 0.75 |
| **CFS** (B) | NHLBI Cleveland Family Study (CFS) Candidate Gene Association Resource (CARe) (phs000284) | Family study of sleep apnea (Cleveland), multiple visits | 2,339 | 5 | 8 | 8 | 3.5 | 0.84 | 0.86 | 0.87 | 0.59 |
| **HVH** (B) | Heart and Vascular Health Study (HVH) (phs001013) | Case-control study of incident cardiovascular events | 38 | 4 | 6 | 6 | 3.0 | 0.80 | 0.80 | 0.80 | 0.80 |
| **GeneSTAR** (B) | NHLBI TOPMed: GeneSTAR (Genetic Study of Atherosclerosis Risk) (phs001218) | Families of people with early-onset coronary disease | 157 | 5 | 3 | 3 | 3.3 | 0.86 | 0.86 | 0.86 | 0.62 |
| **HCHS_SOL** (B) | Hispanic Community Health Study /Study of Latinos (HCHS/SOL) (phs000810) | Hispanic/Latino adults of diverse backgrounds in 4 US cities (2008–11) | 293 | 5 | 9 | 9 | 2.3 | 0.79 | 0.85 | 0.85 | 0.80 |
| **GENOA** (B) | Genetic Epidemiology Network of Arteriopathy (GENOA) (phs001238) | Hypertensive sibships: African American (Jackson) and non-Hispanic White (Rochester) arms | 1,122 | 40 | 9 | 9 | 4.2 | 0.97 | 0.97 | 0.97 | 0.42 |
| **Amish** (B) | NHLBI TOPMed: Genetics of Cardiometabolic Health in the Amish (phs000956) | Old Order Amish of Lancaster County, PA | 74 | 5 | 6 | 6 | 1.7 | 0.95 | 0.95 | 0.95 | 0.58 |
| **COPDGene** (B) | Genetic Epidemiology of COPD (COPDGene) (phs000179) | Current and former smokers with and without COPD | 368 | 7 | 9 | 9 | 4.1 | 0.92 | 0.92 | 0.85 | 0.84 |
| **Mayo_VTE_TOPMed** (B) | NHLBI TOPMed: Whole Genome Sequencing of Venous Thromboembolism (WGS of VTE) (phs001402) | Venous thromboembolism study (Mayo Clinic), whole-genome sequencing phase | 59 | 4 | 5 | 5 | 2.8 | 0.85 | 1.00 | 0.82 | 0.90 |
| **Mayo_VTE_GENEVA** (B) | NHGRI Genome-Wide Association Study of Venous Thromboembolism (GWAS of VTE) (phs000289) | Venous thromboembolism case-control study (Mayo Clinic), GWAS phase | 53 | 4 | 5 | 5 | 2.8 | 1.00 | 1.00 | 0.98 | 0.90 |
| **WGHS** (B) | NHLBI TOPMed: Novel Risk Factors for the Development of Atrial Fibrillation in Women (phs001040) | Women's Genome Health Study: atrial fibrillation in women | 61 | 4 | 3 | 3 | 1.7 | 1.00 | 1.00 | 1.00 | 1.00 |
| **GOLDN** (C) | Genetics of Lipid Lowering Drugs and Diet Network (GOLDN) Lipidomics Study (phs000741) | Families studied for lipid response to fenofibrate and a high-fat meal | 123 | 5 | 1 | 1 | 1.0 | 0.70 | 0.70 | 0.70 | 0.70 |
| **SAGE** (C) | NHLBI TOPMed: Study of African Americans, Asthma, Genes and Environment (SAGE) Study (phs000921) | African American youth with and without asthma | 28 | 4 | 2 | 2 | 1.5 | 1.00 | 1.00 | 1.00 | 1.00 |
| **CCAF** (C) | NHLBI TOPMed: Cleveland Clinic Atrial Fibrillation (CCAF) Study (phs001189) | Atrial fibrillation case series (Cleveland Clinic) | 39 | 5 | 2 | 2 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **MGH** (C) | MGH Atrial Fibrillation Study (phs001001) | Atrial fibrillation study (Massachusetts General Hospital) | 47 | 7 | 2 | 2 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **Partners** (C) | NHLBI TOPMed: Partners HealthCare Biobank (phs001024) | Hospital biobank sample (atrial fibrillation) | 32 | 4 | 2 | 2 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **VAFAR** (C) | NHLBI TOPMed: The Vanderbilt AF Ablation Registry (phs000997) | Atrial fibrillation ablation registry (Vanderbilt) | 31 | 4 | 2 | 2 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **VU** (C) | NHLBI TOPMed: The Vanderbilt Atrial Fibrillation Registry (phs001032) | Atrial fibrillation registry (Vanderbilt) | 38 | 5 | 2 | 2 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **DHS** (C) | NHLBI TOPMed: Diabetes Heart Study (DHS) African American Coronary Artery Calcification (AA CAC) (phs001412) | Families with type 2 diabetes; African American coronary calcium substudy | 54 | 5 | 1 | 1 | 1.0 | 1.00 | 1.00 | 1.00 | 1.00 |

**Columns:**
- **Variables / tables:** the size of the cohort's public dbGaP catalog given to the agent.
- **Curator units merged:** how many separate TOPMed harmonization units, such as sub-cohorts or recruitment arms, the curators wrote for this cohort's pairs. More than one per pair means the agent must cover several participant groups.
- **Scores:** mean code score over the cohort's pairs.

Study names come from the dbGaP files. Design summaries are brief descriptions of each study's published design.

**What this means for the benchmark:** the hard core is the 7 large cohorts (106 of the 197 pairs). A harder future version should weight them, and add more multi-exam cohorts, rather than add more small studies.
