# Roadmap: what is pending before these environments are stable

Status as of 2026-12-08. Citations were checked by web search; items marked [abstract] are conference abstracts, not peer-reviewed papers.

## Where each environment stands (after the 4-model calibration)

| Environment | Training value | Main remaining blocker |
|---|---|---|
| clinvar_reclassification | High (hardened: Sonnet 0.74, Opus 0.51, Haiku 0.36) | Rolling time split as new models' cutoffs move |
| gtex_confounded_de | High (Haiku 0.37 to Sonnet 0.90) | Curriculum not yet checked against training runs |
| gtex_contamination | High (pass^3 at most 0.20) | Same |
| dbgap_harmonization | High (Haiku 0.60 to Fable 0.80) | Keys come from one curator; the expert review workbooks are not filled in |
| ohdsi_phenotypes | Medium (all models 0.76–0.78) | Likely key-ambiguity ceiling; needs expert adjudication |
| gtex_provenance | Medium (0.81–0.89) | Harder knobs needed for frontier models |
| cdisc_adam | Warm-up (0.95–0.98, even with BDS and re-run code) | Needs held-out or synthetic trials |

## Done (2026-12-07)
- Outcome-based OHDSI reward on a synthetic population of 274k patients. Equivalence-aware dbGaP reward, plus an optional LLM judge.
- Reward-hacking audits on all seven environments. Loopholes closed in dbGaP (age credit), GTEx contamination ("everything clean" scored 0.37) and confounded DE, ClinVar (all-pathogenic), and CDISC (constant columns).
- ClinVar hardened: a reward relative to the prior, batched episodes, a gene-family split and a wider label set. CDISC extended: 7 BDS datasets, ambiguity episodes, and a required `derive.py`.
- Infrastructure: repeated attempts, resume, saved answers, pass@k and pass^k with clustered SEs, pass-rate filtering, curriculum staging, a memorization check, Docker graders, and an OpenAI (Codex CLI) runner.
- Calibration across 4 Claude models: 40 episodes × 3 attempts per environment.

## Pending, in priority order

1. **Expert adjudication.** Fill in `rl/review/` (the 54 dbGaP pairs and a blinded review of 195 variables), then audit the OHDSI keys where all four models disagree with them.
2. **Rerun Fable on the GTEx environments** (blocked by an account spend limit), and run the OpenAI models (blocked until API credit is added).
3. **Make the remaining saturated tasks hard:** CDISC needs synthetic or held-out trials; GTEx provenance needs harder knobs.
4. **Pass-rate filtering for the model being trained,** and a curriculum validated with actual RL training runs.
5. **Memorization checks at scale.** A spot check found that Haiku recalls single-concept OHDSI warm-ups (such as Cough) with no data.
6. **Engineering:** build and test the Docker image; the full OMOP vocabulary (Athena) for OHDSI.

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
