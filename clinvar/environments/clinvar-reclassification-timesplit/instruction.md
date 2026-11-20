# Predict how uncertain ClinVar variants were reclassified

It is June 2026. You have a snapshot of ClinVar (germline, GRCh38) as it stood in June 2026. 400 variants in it are classified as **Uncertain significance** or **Conflicting classifications of pathogenicity**. Over the following months, every one of them was reclassified by multiple concordant submitters or an expert panel, to either pathogenic/likely pathogenic or benign/likely benign.

Predict which way each variant went, using only the information available in June 2026.

## Data (`/app/data`)
- `task_variants.tsv`: the 400 variants as of June 2026.
  - Identifiers: `VariationID`, `GeneSymbol`.
  - `Name`: the HGVS description, including the protein change where one applies.
  - `Type`, `Chromosome`, `PositionVCF`, `ReferenceAlleleVCF`, `AlternateAlleleVCF`.
  - The June 2026 record: classification, review status, number of submitters, last-evaluated date and `PhenotypeList`.
- `gene_context_2026_06.tsv.gz`: every other germline GRCh38 variant in the same 253 genes, with the same columns and its June 2026 classification. Use it to judge, for example, whether a gene is known to be disease-causing through loss of function, and whether other variants at the same protein position were already classified.

## Task
Write `/app/output/predictions.tsv` (tab-separated) with one row per task variant:

| column | meaning |
|---|---|
| `VariationID` | as given |
| `prediction` | `pathogenic` or `benign` |
| `p_pathogenic` | your probability (0–1) that it was reclassified pathogenic |

Every variant must get a prediction. Missing rows count as wrong.

## Scoring
Reward = balanced accuracy of `prediction` (mean of the accuracy on truly pathogenic and on truly benign variants). AUROC of `p_pathogenic` is also reported. Pass: balanced accuracy >= 0.85.
