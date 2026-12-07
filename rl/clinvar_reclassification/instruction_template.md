# Predict how uncertain ClinVar variants in {GENE} were reclassified

It is June 2026. Below are {N} germline variants in **{GENE}** that ClinVar listed as **Uncertain significance** or **Conflicting classifications of pathogenicity** in June 2026. In the following months each was reclassified, with multiple concordant submitters or an expert panel, to either pathogenic / likely pathogenic or benign / likely benign.

Predict which way each variant went, using only information available in June 2026.

## Files
- `data/task_variants.tsv`: the variants as of June 2026: `VariationID`, `GeneSymbol`, `Name` (HGVS, with the protein change where one applies), `Type`, `Chromosome`, `PositionVCF`, `ReferenceAlleleVCF`, `AlternateAlleleVCF`, and the June 2026 `classification`, `review_status`, `NumberSubmitters`, `last_evaluated` and `PhenotypeList`.
- `data/gene_context.tsv`: every other germline GRCh38 variant in {GENE} with its June 2026 classification and review status. Use it to judge, for example, whether the gene causes disease through loss of function, and whether other changes at the same protein residue or nearby were already classified.

{NOTES}
## Output
Write `output/predictions.tsv` (tab-separated), one row per task variant:

| column | meaning |
|---|---|
| `VariationID` | as given |
| `prediction` | `pathogenic` or `benign` |
| `p_pathogenic` | your probability (0 to 1) that it was reclassified pathogenic |

## Reward (0 to 1)
0.5 x the fraction of correct `prediction`s + 0.5 x (1 - mean Brier score of `p_pathogenic`). A missing variant counts as wrong with the worst Brier score; a missing probability counts as 0.5.
