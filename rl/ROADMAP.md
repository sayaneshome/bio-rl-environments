# Roadmap: what is pending before these environments are stable

Status as of 2026-12-06. Citations were checked by web search; items marked [abstract] are conference abstracts, not peer-reviewed papers.

## Where each environment stands

| Environment | Training value now | Main blocker |
|---|---|---|
| dbgap_harmonization | Good: rewards spread over 0.1–0.9 | Key is one curator's choice; equally valid alternatives score < 1 |
| ohdsi_phenotypes | Good: rewards spread over 0.1–0.9 | Key noise in the Phenotype Library; small Opus–Haiku gap suggests a key-ambiguity ceiling |
| gtex_* (3) | Promising: procedural, unlimited, seeds private | Small calibration; needs a difficulty curriculum checked against models |
| clinvar_reclassification | Weak for frontier models (Opus 0.95) | Too easy; base-rate prior is strong |
| cdisc_adam | Warm-up only (both models 0.99) | Solved; only one public study with official ADaM |

## Pending, in priority order

1. **Outcome-based rewards for dbGaP and OHDSI.** Score by what the answer *does*, not by overlap with one key: run an OHDSI concept set on a synthetic OMOP CDM and compare cohort membership (the PheValuator idea); run a harmonization on dbGaP-like tables and compare harmonized values. This removes the alternative-answer ceiling (task validity, Zhu et al. 2025).
2. **Pass-rate filtering per target policy.** Keep episodes whose pass rate for the model being trained is about 0.1–0.9; groups that are all 0 or all 1 give GRPO no gradient (DAPO, 2025), and RLVR on already-solved items mostly sharpens sampling (Yue et al. 2025). Needs repeated runs (k ≥ 4) per episode.
3. **Larger calibration.** All test episodes, k repeats, Haiku/Sonnet/Opus/Fable. Report pass@k and pass^k with standard errors clustered by base episode, because variants are correlated copies (τ-bench 2024; Miller 2024).
4. **Expert adjudication of key disagreements.** Where strong models consistently disagree with the key, send the item to an expert or a rubric judge (HLE-Verified 2026; Rubrics as Rewards 2025). The dbGaP adjudication workbook (54 pairs) and blinded review are still open. An OHDSI audit of Phenotype Library source concepts found errors in the key (Dymshyts, OHDSI 2025 [abstract]).
5. **Reward-hacking audit** with the agentic-benchmark checklist: degenerate answers (all-pathogenic, huge concept sets, constant columns), hint leakage across variants, metric gaming. Reward hacking in production RL generalised to broader misalignment (MacDiarmid et al., Anthropic 2025), so this is a safety item too.
6. **GTEx curriculum and multi-step tools.** Expose knobs as a curriculum: contamination fraction, swaps between related donors, confounder–exposure correlation, negative controls present or not.
7. **ClinVar: make it hard.** Rolling time split past each model's cutoff; split by protein (Grimm et al. 2015); a metric that rewards beating the ~75% "VUS goes benign" prior; hard subsets with conflicting submitters.
8. **CDISC: replace the public pilot.** Synthetic or held-out trials with ambiguous specs, executed code, and CDISC CORE conformance checks; add BDS datasets (ADVS, ADLB, ADTTE).
9. **Engineering.** Container image per environment (offline, pinned packages); memorisation check with data withheld; full OMOP vocabulary (Athena) for OHDSI; LLM judge as a second reward for dbGaP in the episodic version.

## Literature

**Building RL environments and benchmarks**
- Zhu, Kang et al. *Establishing Best Practices for Building Rigorous Agentic Benchmarks.* 2025. https://arxiv.org/abs/2507.02825
- ByteDance Seed. *DAPO.* 2025. https://arxiv.org/abs/2503.14476
- Yue et al. *Does Reinforcement Learning Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?* 2025. https://arxiv.org/abs/2504.13837
- Yao et al. *τ-bench.* 2024. https://arxiv.org/abs/2406.12045
- Lambert et al. *Tülu 3* (RLVR). 2024. https://arxiv.org/abs/2411.15124
- Stojanovski et al. *Reasoning Gym.* 2025. https://arxiv.org/abs/2505.24760
- Pan et al. *SWE-Gym.* 2024. https://arxiv.org/abs/2412.21139 · Yang et al. *SWE-smith.* 2025. https://arxiv.org/abs/2504.21798
- Nebius. *SWE-rebench.* 2025. https://arxiv.org/abs/2505.20411 · Jain et al. *LiveCodeBench.* 2024. https://arxiv.org/abs/2403.07974
- Phan et al. *Humanity's Last Exam.* 2025. https://arxiv.org/abs/2501.14249 · *HLE-Verified.* 2026. https://arxiv.org/abs/2602.13964
- Gunjal et al. *Rubrics as Rewards.* 2025. https://arxiv.org/abs/2507.17746
- MacDiarmid et al. *Natural Emergent Misalignment from Reward Hacking in Production RL.* 2025. https://arxiv.org/abs/2511.18397
- Miller. *Adding Error Bars to Evals.* 2024. https://arxiv.org/abs/2411.00640
- Zhao et al. *Absolute Zero.* 2025. https://arxiv.org/abs/2505.03335

**Closest biomedical agent benchmarks** (none targets data stewardship or uses curator artifacts as keys)
- BixBench (FutureHouse 2025) https://arxiv.org/abs/2503.00096 · LAB-Bench (2024) https://arxiv.org/abs/2407.10362
- BioML-bench (2025) https://www.biorxiv.org/content/10.1101/2025.09.01.673319
- Biomni (Huang et al. 2025) https://www.biorxiv.org/content/10.1101/2025.05.30.656746 · https://github.com/snap-stanford/Biomni
- BioDiscoveryAgent (2025) https://arxiv.org/abs/2405.17631 · CellAgent (2024) https://arxiv.org/abs/2407.09811
- MedAgentBench (2025) https://arxiv.org/abs/2501.14654 · EHRSHOT (2023) https://arxiv.org/abs/2307.02028
- ScienceAgentBench https://arxiv.org/abs/2410.05080 · DiscoveryBench https://arxiv.org/abs/2407.01725 · SciCode https://arxiv.org/abs/2407.13168 · BioCoder https://arxiv.org/abs/2308.16458

**Per environment**
- dbGaP: Stilp et al. *A System for Phenotype Harmonization in TOPMed.* Am J Epidemiol 2021. https://academic.oup.com/aje/article/190/10/1977/6228144 · Li et al. *LLMs for biomedical data harmonization.* PLoS One 2025. https://arxiv.org/abs/2411.02730 · CDEMapper 2024. https://arxiv.org/abs/2412.00491
- OHDSI: Yan et al. *LLMs facilitate the generation of EHR phenotyping algorithms.* JAMIA 2024 (PMID 38613820) · Tekumalla et al. Genomics Inform 2024 (PMC11529293) · Swerdel, OHDSI 2025 [abstract] · Dymshyts, OHDSI 2025 [abstract] · Phenelope https://ohdsi.github.io/Phenelope
- ClinVar: Grimm et al. *Circularity in variant-effect predictors.* Hum Mutat 2015. https://pmc.ncbi.nlm.nih.gov/articles/PMC4409520 · ClinVar reclassification rates https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6873511/
- CDISC: Yang et al. *LLMs to generate clinical trial tables and figures.* 2024. https://arxiv.org/abs/2409.12046 · PharmaSUG 2026 SS-261, AI-431 [industry papers]
- GTEx: Nieuwenhuis et al. *Consistent RNA sequencing contamination in GTEx.* Nat Commun 2020. https://doi.org/10.1038/s41467-020-15821-9 · Pedersen et al. *Somalier.* Genome Med 2020 · Westra et al. *MixupMapper.* Bioinformatics 2011 · Leek & Storey *SVA.* PLoS Genet 2007 · Gagnon-Bartsch & Speed *RUV-2.* Biostatistics 2012 · Wang et al. *CATE.* https://arxiv.org/abs/1508.04178
