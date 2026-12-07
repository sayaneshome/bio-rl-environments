"""ClinVar time-split reclassification episodes: one gene (or a chunk of <= 12 of its variants) per episode.
Predict whether each variant that was Uncertain / Conflicting in June 2026 was reclassified pathogenic or benign
by November 2026 (after the models' training data). Only June 2026 records reach the workspace.
Reward = 0.5 x accuracy of `prediction` + 0.5 x (1 - mean Brier score of `p_pathogenic`); missing rows score 0."""
import json, random, re, shutil, pathlib, functools
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).parent
OUTPUT_FILE = "output/predictions.tsv"
P = {"Pathogenic", "Likely pathogenic", "Pathogenic/Likely pathogenic"}; B = {"Benign", "Likely benign", "Benign/Likely benign"}
@functools.lru_cache(maxsize=1)
def _task(): return pd.read_csv(HERE / "data/task_variants.tsv.gz", sep="\t", dtype=str).set_index("VariationID")
@functools.lru_cache(maxsize=1)
def _ctx(): return {g: d.reset_index(drop=True) for g, d in pd.read_csv(HERE / "data/gene_context.tsv.gz", sep="\t", dtype=str).groupby("GeneSymbol")}
def context(ep):
    c = _ctx().get(ep["gene"]); return c[~c.VariationID.isin(set(ep["variation_ids"]))] if c is not None else pd.DataFrame()
# ---------- variants ----------
def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "obfuscate_ids": True, "shuffle_rows": True, "hide_phenotypes": r.random() < 0.3, "drop_context": r.random() < 0.25}
@functools.lru_cache(maxsize=64)
def _id_map(episode_id, gene, vids):
    ids = sorted(set(vids) | set(_ctx().get(gene, pd.DataFrame({"VariationID": []})).VariationID))
    r = random.Random(f"ids|{episode_id}")
    return dict(zip(ids, (str(n) for n in r.sample(range(10**7, 10**8), len(ids)))))
def _map(ep):
    return _id_map(ep["episode_id"], ep["gene"], tuple(ep["variation_ids"])) if (ep.get("variant") or {}).get("obfuscate_ids") else None
def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    v = ep.get("variant") or {}; m = _map(ep)
    t = _task().loc[ep["variation_ids"]].reset_index(); c = context(ep).copy()
    if v.get("hide_phenotypes"): t["PhenotypeList"] = "(withheld)"
    if m: t["VariationID"] = t.VariationID.map(m); c["VariationID"] = c.VariationID.map(m)
    if v.get("shuffle_rows"): t = t.sample(frac=1, random_state=v["seed"]); c = c.sample(frac=1, random_state=v["seed"])
    elif len(c): c = c.sort_values("PositionVCF", key=lambda x: pd.to_numeric(x, errors="coerce"))
    t.to_csv(work / "data/task_variants.tsv", sep="\t", index=False)
    notes = []
    if v.get("drop_context"): notes.append("- **No gene context in this episode.** Judge each variant from its own record and your knowledge of the gene.")
    else: c.to_csv(work / "data/gene_context.tsv", sep="\t", index=False)
    if v.get("hide_phenotypes"): notes.append("- `PhenotypeList` is withheld in this episode.")
    if m: notes.append("- VariationIDs in this episode are local to it; they are not real ClinVar IDs.")
    tx = (HERE / "instruction_template.md").read_text().replace("{GENE}", ep["gene"]).replace("{N}", str(len(t)))
    tx = tx.replace("{NOTES}", ("## Notes for this episode\n" + "\n".join(notes) + "\n") if notes else "")
    (work / "instruction.md").write_text(tx)
    return work
# ---------- answers and reward ----------
def load_answer(path):
    d = pd.read_csv(path, sep="\t", dtype=str)
    d.columns = [x.strip() for x in d.columns]
    return {"predictions": {str(r.VariationID).strip(): {"prediction": str(getattr(r, "prediction", "")).strip().lower(),
            "p_pathogenic": getattr(r, "p_pathogenic", None)} for r in d.itertuples()}}
def reward(ep, answer, key):
    m = _map(ep); preds = (answer or {}).get("predictions", {}) or {}
    acc, brier = [], []
    for vid, lab in key["labels"].items():
        x = preds.get(m[vid] if m else vid); y = 1.0 if lab == "pathogenic" else 0.0
        if not isinstance(x, dict): acc.append(0.0); brier.append(1.0); continue
        acc.append(float(x.get("prediction") == lab))
        try: p = float(x.get("p_pathogenic")); p = 0.5 if np.isnan(p) else min(1.0, max(0.0, p))
        except (TypeError, ValueError): p = 0.5
        brier.append((p - y) ** 2)
    a, b = float(np.mean(acc)), float(np.mean(brier))
    return {"reward": 0.5 * a + 0.5 * (1 - b), "accuracy": a, "brier": b, "n_variants": len(acc),
            "n_answered": sum(1 for v in key["labels"] if (m[v] if m else v) in preds)}
def key_in_episode_ids(ep, key):
    m = _map(ep)
    return {"predictions": {(m[v] if m else v): {"prediction": l, "p_pathogenic": 1.0 if l == "pathogenic" else 0.0} for v, l in key["labels"].items()}}
# ---------- simple baseline used to set difficulty ----------
def _conseq(n):
    n = str(n)
    if re.search(r"p\.[A-Z][a-z]{2}\d+(Ter|\*)|fs", n) or re.search(r"c\.[\d_]+[+-][12][ACGT]>|c\.-?\d+[+-][12]\b", n): return "lof"
    if re.search(r"p\.[A-Z][a-z]{2}\d+=", n) or "p.(=)" in n: return "syn"
    if re.search(r"c\.\d+[+-]\d{2,}", n) and "p." not in n: return "deep_intronic"
    return "other"
_pos = lambda n: (m := re.search(r"p\.[A-Z][a-z]{2}(\d+)", str(n))) and m.group(1)
def baseline_answer(ep):
    c = context(ep); isP = c.classification.isin(P) if len(c) else pd.Series(dtype=bool); isB = c.classification.isin(B) if len(c) else pd.Series(dtype=bool)
    prior = (isP.sum() + 1) / (isP.sum() + isB.sum() + 2); ppos = set(c.Name[isP].map(_pos)) - {None} if len(c) else set()
    out = {}
    for vid, r in _task().loc[ep["variation_ids"]].iterrows():
        k = _conseq(r.Name); p = 0.9 if k == "lof" else (0.1 if k in ("syn", "deep_intronic") else prior)
        if _pos(r.Name) and _pos(r.Name) in ppos: p = max(p, 0.8)
        out[vid] = {"prediction": "pathogenic" if p >= 0.5 else "benign", "p_pathogenic": round(float(p), 3)}
    return {"predictions": out}
