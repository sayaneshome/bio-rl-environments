# ClinVar time-split variant reclassification

**Task:** it is June 2026. Predict whether 400 ClinVar variants that were *Uncertain significance* or *Conflicting* in June 2026 were later reclassified as pathogenic or benign. The agent sees only the June 2026 snapshot: the variants themselves, plus every other variant in the same 253 genes.

**Ground truth:** reclassifications by multiple concordant submitters or an expert panel (at least 2-star review) in the November 2026 release. These come **after** the June 2026 training cutoff of the Claude models evaluated, so the answers cannot have been memorised. The set is 200 pathogenic and 200 benign, with at most 8 variants per gene.

**Scoring:** balanced accuracy, with AUROC also reported. The pass mark of 0.85 was fixed before any model run.

| Run | Balanced accuracy | AUROC |
|---|---|---|
| Majority guess | 0.50 | |
| Gene prior | 0.55 | |
| Variant type + gene prior | 0.64 | |
| + same-residue pathogenic in gene context | 0.735 | |
| Claude Opus 5.5 (blind) | **0.883** | 0.943 |
| Claude Fable 5.2 (blind) | **0.905** | 0.951 |

**Finding:** both models pass. They trained gradient-boosting classifiers on the gene-context variants, using variant type, residue and submitter signals, and generalised to later reclassifications they could not have seen. The test is genuinely uncontaminated, but frontier models already handle it.

Data: ClinVar variant_summary (NCBI, public domain), monthly archives 2026-06 and 2026-11. The answer key is not included.
