# Predict how uncertain ClinVar variants were reclassified

It is June 2026. Below are {N} germline variants in **{GENE}** that ClinVar listed as **Uncertain significance** or **Conflicting classifications of pathogenicity** in June 2026. In the following months each was reclassified, by at least one submitter providing assertion criteria (in some cases several concordant submitters or an expert panel), to either pathogenic / likely pathogenic or benign / likely benign.

Predict which way each variant went, using only information available in June 2026.

## Files
- `data/task_variants.tsv`: the variants as of June 2026: `VariationID`, `GeneSymbol`, `Name` (HGVS, with the protein change where one applies), `Type`, `Chromosome`, `PositionVCF`, `ReferenceAlleleVCF`, `AlternateAlleleVCF`, and the June 2026 `classification`, `review_status`, `NumberSubmitters`, `last_evaluated` and `PhenotypeList`.
- `data/gene_context.tsv`: every other germline GRCh38 variant in these genes ({GENE}), with `GeneSymbol`, its June 2026 `classification`, `review_stars` (ClinVar review stars: 0 no assertion criteria, 1 single submitter or conflicting, 2 multiple concordant submitters, 3 expert panel, 4 practice guideline) and `NumberSubmitters` (`Name` is the HGVS description, giving the variant type and the protein change). Use it to judge, for example, whether each gene causes disease through loss of function, and whether other changes at the same protein residue or nearby were already classified.

{NOTES}
## Output
Write `output/predictions.tsv` (tab-separated), one row per task variant:

| column | meaning |
|---|---|
| `VariationID` | as given |
| `prediction` | `pathogenic` or `benign` |
| `p_pathogenic` | your probability (0 to 1) that it was reclassified pathogenic |

## Reward (0 to 1)
Your probabilities are compared with a simple gene-context baseline (the gene's share of pathogenic variants, loss-of-function and synonymous calls from the HGVS name, and pathogenic variants already at the same residue).

Reward = 0.25 x the fraction of correct `prediction`s + 0.75 x Brier skill, where Brier skill = max(0, 1 - your mean Brier score / the baseline's mean Brier score). Matching the baseline earns no skill credit; only better-calibrated, better-informed probabilities do. A missing variant counts as wrong with the worst Brier score; a missing probability counts as 0.5.
