import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Build rl/clinvar_reclassification (v2, hardened) from two ClinVar variant_summary snapshots (June and November 2026).

Episode = a batch of 8-12 variants: whole genes packed together, large genes split into chunks: predict whether each variant that was Uncertain /
Conflicting in June 2026 went pathogenic or benign by November 2026.

v2 changes (to make the environment hard for frontier models):
- Labels: November classification P/LP or B/LB with >= 1-star review ("criteria provided", single submitter included,
  plus multiple concordant submitters, expert panel, practice guideline). v1 used >= 2-star only (1,054 variants);
  adding single-submitter reclassifications gives ~2,500 variants, mostly missense, where the gene-context prior is
  close to a coin flip. Each variant's November review tier is kept in the key (not shown to the agent).
- Reward is relative to a gene-context baseline prior q (gene P/LP fraction, LoF / synonymous call from HGVS,
  same-residue pathogenic evidence): 0.25 x accuracy + 0.75 x Brier skill, skill = max(0, 1 - Brier(p) / Brier(q)).
  Copying the prior earns 0 skill. q is stored per variant in keys/ only.
- Test split by gene family (alphabetic symbol prefix: KCNQ1/KCNH2/KCNE1 -> KCN, MYH7/MYH6 -> MYH, ...), so paralogs
  never sit on both sides.
- Difficulty from hardness features: baseline wrong, missense with no same-residue evidence, conflicting submitters.

Only June 2026 records are written to data/; the November labels go to keys/ only.

  BIO_RL_RAW=~/Desktop/new_envs_raw python rl/builders/build_clinvar_rl.py
expects $BIO_RL_RAW/clinvar/variant_summary_2026-06.txt.gz and variant_summary_2026-11.txt.gz
(https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/archive/)."""
import json, random, re, sys, numpy as np, pandas as pd
OUT = RL / "clinvar_reclassification"; sys.path.insert(0, str(OUT))
U = {"Uncertain significance", "Conflicting classifications of pathogenicity"}
P = {"Pathogenic", "Likely pathogenic", "Pathogenic/Likely pathogenic"}; B = {"Benign", "Likely benign", "Benign/Likely benign"}
OK = {"criteria provided, single submitter": 1, "criteria provided, multiple submitters, no conflicts": 2, "reviewed by expert panel": 3, "practice guideline": 4}
USE = ["Type", "Name", "GeneSymbol", "ClinicalSignificance", "LastEvaluated", "PhenotypeList", "OriginSimple", "Assembly", "ReviewStatus",
       "NumberSubmitters", "VariationID", "Chromosome", "PositionVCF", "ReferenceAlleleVCF", "AlternateAlleleVCF"]
def load(f, cols=USE):
    d = pd.read_csv(f"{RAW}/clinvar/{f}", sep="\t", usecols=cols, dtype=str, low_memory=False)
    d = d[(d.Assembly == "GRCh38") & d.OriginSimple.str.contains("germline", na=False)].drop_duplicates("VariationID")
    return d.set_index("VariationID")
a = load("variant_summary_2026-06.txt.gz")
b = load("variant_summary_2026-11.txt.gz", ["VariationID", "ClinicalSignificance", "ReviewStatus", "OriginSimple", "Assembly"])
j = a.join(b[["ClinicalSignificance", "ReviewStatus"]].add_suffix("_t1"), how="inner")
s = j[j.ClinicalSignificance.isin(U) & j.ClinicalSignificance_t1.isin(P | B) & j.ReviewStatus_t1.isin(set(OK))]
s = s[s.GeneSymbol.notna() & ~s.GeneSymbol.str.contains(";", regex=False) & (s.GeneSymbol != "-")]
s = s.assign(label=s.ClinicalSignificance_t1.map(lambda x: "pathogenic" if x in P else "benign"), stars=s.ReviewStatus_t1.map(OK))
print("reclassified:", len(s), s.label.value_counts().to_dict(), "genes", s.GeneSymbol.nunique(), "| stars", s.stars.value_counts().to_dict())
REN = {"ClinicalSignificance": "classification", "ReviewStatus": "review_status", "LastEvaluated": "last_evaluated"}
TASK_COLS = ["GeneSymbol", "Name", "Type", "Chromosome", "PositionVCF", "ReferenceAlleleVCF", "AlternateAlleleVCF",
             "ClinicalSignificance", "ReviewStatus", "NumberSubmitters", "LastEvaluated", "PhenotypeList"]
CTX_COLS = ["GeneSymbol", "Name", "PositionVCF", "ClinicalSignificance", "ReviewStatus", "NumberSubmitters"]   # HGVS Name carries type and alleles
task = a.loc[s.index, TASK_COLS].rename(columns=REN).reset_index()
task.to_csv(OUT / "data/task_variants.tsv.gz", sep="\t", index=False, compression="gzip")
ctx = a[a.GeneSymbol.isin(set(s.GeneSymbol))][CTX_COLS].rename(columns=REN).reset_index()
ctx["_p"] = pd.to_numeric(ctx.PositionVCF, errors="coerce"); ctx = ctx.sort_values(["GeneSymbol", "_p"]).drop(columns="_p")
STARS = {"practice guideline": 4, "reviewed by expert panel": 3, "criteria provided, multiple submitters, no conflicts": 2,
         "criteria provided, conflicting classifications": 1, "criteria provided, single submitter": 1}
ctx["review_stars"] = ctx.review_status.map(STARS).fillna(0).astype(int); ctx = ctx.drop(columns="review_status")   # keeps data/ < 20 MB
ctx.to_csv(OUT / "data/gene_context.tsv.gz", sep="\t", index=False, compression="gzip")
print("task rows", len(task), "| context rows", len(ctx), "| context MB", round((OUT / "data/gene_context.tsv.gz").stat().st_size / 1e6, 1))
import episode as E
E._task.cache_clear(); E._ctx.cache_clear()
# ---- episodes: one gene, chunks of <= 12; test split by gene family ----
fam = lambda g: (re.match(r"[A-Z]+", g) or [g])[0]
fams = sorted({fam(g) for g in s.GeneSymbol}); rng = random.Random(20261207); rng.shuffle(fams)
nv = s.GeneSymbol.map(fam).value_counts(); test_f, acc = set(), 0
for f in fams:                                           # fill test to ~30% of variants, family by family
    if acc < 0.3 * len(s): test_f.add(f); acc += nv[f]
eps, keys = [], {"train": {}, "test": {}}
MIN_B, MAX_B = 8, 12
for sp in ("train", "test"):                              # pack whole genes (big genes in chunks) into batches of 8-12 variants
    gl = sorted(g for g in s.GeneSymbol.unique() if (fam(g) in test_f) == (sp == "test")); random.Random(f"pack|{sp}").shuffle(gl)
    units = []
    for g in gl:
        vids = sorted(s.index[s.GeneSymbol == g], key=int); random.Random(g).shuffle(vids)
        n = -(-len(vids) // MAX_B); units += [(g, sorted(vids[i::n], key=int)) for i in range(n)]
    big = [u for u in units if len(u[1]) >= MIN_B]; small = [u for u in units if len(u[1]) < MIN_B]
    batches = [[u] for u in big]; cur = []
    for u in small:
        if sum(len(x[1]) for x in cur) + len(u[1]) > MAX_B: batches.append(cur); cur = []
        cur.append(u)
    if cur:
        if sum(len(x[1]) for x in cur) >= MIN_B or not batches: batches.append(cur)
        else: batches[-1] += cur
    for i, bt in enumerate(batches):
        g_ = [g for g, _ in bt]; ch = sorted([v for _, vs in bt for v in vs], key=int)
        eid = f"clinvar-{sp}-{i+1:03d}-{g_[0]}" + (f"+{len(g_)-1}" if len(g_) > 1 else "")
        ep = {"episode_id": eid, "genes": sorted(set(g_)), "families": sorted({fam(g) for g in g_}), "split": sp, "n_variants": len(ch), "variation_ids": ch}
        prior = E.baseline_answer(ep)["predictions"]
        keys[sp][eid] = {"labels": {v: s.at[v, "label"] for v in ch}, "prior": {v: prior[v]["p_pathogenic"] for v in ch},
                         "stars": {v: int(s.at[v, "stars"]) for v in ch}}
        eps.append(ep)
# ---- hardness features and baseline -> difficulty ----
for ep in eps:
    k = keys[ep["split"]][ep["episode_id"]]; t = E._task().loc[ep["variation_ids"]]; feats = E.hardness(ep, t)
    wrong = [float((k["prior"][v] >= 0.5) != (k["labels"][v] == "pathogenic")) for v in ep["variation_ids"]]
    ep["baseline_wrong_frac"] = round(float(np.mean(wrong)), 3)
    ep["missense_no_evidence_frac"] = feats["missense_no_evidence"]; ep["conflicting_frac"] = feats["conflicting"]
    ep["hardness"] = round(ep["baseline_wrong_frac"] + 0.5 * feats["missense_no_evidence"] + 0.25 * feats["conflicting"], 3)
    ep["baseline_reward"] = round(E.reward(ep, E.baseline_answer(ep), k)["reward"], 3)
# Difficulty from the prior's Brier score: the reward is skill relative to the prior, so a well-calibrated prior
# (low Brier) leaves little room to beat it -> hard; a poor prior -> easy. (Smoke run showed `hardness` tiers inverted.)
for ep in eps:
    k = keys[ep["split"]][ep["episode_id"]]
    ep["prior_brier"] = round(float(np.mean([(k["prior"][v] - (k["labels"][v] == "pathogenic")) ** 2 for v in ep["variation_ids"]])), 4)
h = np.array([e["prior_brier"] for e in eps if e["split"] == "train"]); lo, hi = np.quantile(h, [1 / 3, 2 / 3])
for ep in eps: ep["difficulty"] = "hard" if ep["prior_brier"] <= lo else ("easy" if ep["prior_brier"] > hi else "medium")
for sp in ("train", "test"):
    with open(OUT / f"episodes/{sp}.jsonl", "w") as f:
        for ep in eps:
            if ep["split"] == sp: f.write(json.dumps(ep) + "\n")
    json.dump(keys[sp], open(OUT / f"keys/{sp}_keys.json", "w"), indent=0)
    sel = [e for e in eps if e["split"] == sp]
    print(sp, len(sel), "episodes,", sum(e["n_variants"] for e in sel), "variants, n per episode", min(e["n_variants"] for e in sel), "-", max(e["n_variants"] for e in sel), "| families", len({f for e in sel for f in e["families"]}),
          "| baseline reward", round(np.mean([e["baseline_reward"] for e in sel]), 3), "| baseline wrong", round(np.mean([e["baseline_wrong_frac"] for e in sel]), 3),
          pd.Series([e["difficulty"] for e in sel]).value_counts().to_dict())
print("hardness cutoffs:", round(lo, 3), round(hi, 3))
