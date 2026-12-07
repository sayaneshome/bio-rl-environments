import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Build rl/clinvar_reclassification from two ClinVar variant_summary snapshots (June and November 2026).

Episode = one gene (chunks of <= 12 variants for large genes): predict whether each variant that was Uncertain /
Conflicting in June 2026 went pathogenic or benign by November 2026, where the November classification has
>= 2-star review (multiple concordant submitters, expert panel or practice guideline).
Only June 2026 records are written to data/; the November labels go to keys/ only.

  BIO_RL_RAW=~/Desktop/new_envs_raw python rl/builders/build_clinvar_rl.py
expects $BIO_RL_RAW/clinvar/variant_summary_2026-06.txt.gz and variant_summary_2026-11.txt.gz
(https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/archive/)."""
import json, random, sys, numpy as np, pandas as pd
OUT = RL / "clinvar_reclassification"; sys.path.insert(0, str(OUT))
U = {"Uncertain significance", "Conflicting classifications of pathogenicity"}
P = {"Pathogenic", "Likely pathogenic", "Pathogenic/Likely pathogenic"}; B = {"Benign", "Likely benign", "Benign/Likely benign"}
STRONG = {"criteria provided, multiple submitters, no conflicts", "reviewed by expert panel", "practice guideline"}
USE = ["Type", "Name", "GeneSymbol", "ClinicalSignificance", "LastEvaluated", "PhenotypeList", "OriginSimple", "Assembly", "ReviewStatus",
       "NumberSubmitters", "VariationID", "Chromosome", "PositionVCF", "ReferenceAlleleVCF", "AlternateAlleleVCF"]
def load(f, cols=USE):
    d = pd.read_csv(f"{RAW}/clinvar/{f}", sep="\t", usecols=cols, dtype=str, low_memory=False)
    d = d[(d.Assembly == "GRCh38") & d.OriginSimple.str.contains("germline", na=False)].drop_duplicates("VariationID")
    return d.set_index("VariationID")
a = load("variant_summary_2026-06.txt.gz")
b = load("variant_summary_2026-11.txt.gz", ["VariationID", "ClinicalSignificance", "ReviewStatus", "OriginSimple", "Assembly"])
j = a.join(b[["ClinicalSignificance", "ReviewStatus"]].add_suffix("_t1"), how="inner")
s = j[j.ClinicalSignificance.isin(U) & j.ClinicalSignificance_t1.isin(P | B) & j.ReviewStatus_t1.isin(STRONG)]
s = s[s.GeneSymbol.notna() & ~s.GeneSymbol.str.contains(";", regex=False) & (s.GeneSymbol != "-")]
s = s.assign(label=s.ClinicalSignificance_t1.map(lambda x: "pathogenic" if x in P else "benign"))
print("reclassified:", len(s), s.label.value_counts().to_dict(), "genes", s.GeneSymbol.nunique())
REN = {"ClinicalSignificance": "classification", "ReviewStatus": "review_status", "LastEvaluated": "last_evaluated"}
TASK_COLS = ["GeneSymbol", "Name", "Type", "Chromosome", "PositionVCF", "ReferenceAlleleVCF", "AlternateAlleleVCF",
             "ClinicalSignificance", "ReviewStatus", "NumberSubmitters", "LastEvaluated", "PhenotypeList"]
CTX_COLS = ["GeneSymbol", "Name", "Type", "PositionVCF", "ReferenceAlleleVCF", "AlternateAlleleVCF", "ClinicalSignificance", "ReviewStatus", "NumberSubmitters"]
task = a.loc[s.index, TASK_COLS].rename(columns=REN).reset_index()
task.to_csv(OUT / "data/task_variants.tsv.gz", sep="\t", index=False, compression="gzip")
ctx = a[a.GeneSymbol.isin(set(s.GeneSymbol))][CTX_COLS].rename(columns=REN).reset_index()
ctx["_p"] = pd.to_numeric(ctx.PositionVCF, errors="coerce"); ctx = ctx.sort_values(["GeneSymbol", "_p"]).drop(columns="_p")
for col in ("ReferenceAlleleVCF", "AlternateAlleleVCF"):   # long indel alleles: keep the length only (keeps data/ small)
    ctx[col] = ctx[col].map(lambda x: f"<{len(x)}bp>" if isinstance(x, str) and len(x) > 30 else x)
ctx.to_csv(OUT / "data/gene_context.tsv.gz", sep="\t", index=False, compression="gzip")
print("task rows", len(task), "| context rows", len(ctx))
# ---- episodes: one gene, chunks of <= 12; test split by gene ----
genes = sorted(s.GeneSymbol.unique()); rng = random.Random(20261206); rng.shuffle(genes)
test_g = set(genes[: round(len(genes) * 0.3)])
eps, keys = [], {"train": {}, "test": {}}
for g in sorted(genes):
    vids = sorted(s.index[s.GeneSymbol == g], key=lambda v: int(v)); random.Random(g).shuffle(vids)
    n = -(-len(vids) // 12); chunks = [vids[i::n] for i in range(n)]
    for i, ch in enumerate(chunks):
        eid = f"clinvar-{g}" + (f"-{i+1}" if n > 1 else ""); sp = "test" if g in test_g else "train"
        keys[sp][eid] = {"labels": {v: s.at[v, "label"] for v in sorted(ch, key=int)}}
        eps.append({"episode_id": eid, "gene": g, "split": sp, "n_variants": len(ch), "variation_ids": sorted(ch, key=int)})
# ---- per-episode baseline (gene prior + variant consequence + same-residue rule) -> difficulty ----
import episode as E
for ep in eps:
    ans = E.baseline_answer(ep); ep["baseline_reward"] = round(E.reward(ep, ans, keys[ep["split"]][ep["episode_id"]])["reward"], 3)
br = np.array([e["baseline_reward"] for e in eps]); lo, hi = np.quantile(br, [1 / 3, 2 / 3])
for ep in eps: ep["difficulty"] = "easy" if ep["baseline_reward"] > hi else ("hard" if ep["baseline_reward"] <= lo else "medium")
for sp in ("train", "test"):
    with open(OUT / f"episodes/{sp}.jsonl", "w") as f:
        for ep in eps:
            if ep["split"] == sp: f.write(json.dumps(ep) + "\n")
    json.dump(keys[sp], open(OUT / f"keys/{sp}_keys.json", "w"), indent=0)
    sel = [e for e in eps if e["split"] == sp]
    print(sp, len(sel), "episodes,", sum(e["n_variants"] for e in sel), "variants, baseline mean", round(np.mean([e["baseline_reward"] for e in sel]), 3),
          pd.Series([e["difficulty"] for e in sel]).value_counts().to_dict())
print("difficulty cutoffs (baseline reward):", round(lo, 3), round(hi, 3))
