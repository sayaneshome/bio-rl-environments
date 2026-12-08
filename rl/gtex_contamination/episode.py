"""GTEx contamination-deconvolution episodes: identify contaminating tissues and their read fractions in bulk
RNA-seq libraries, given a reference panel.

Generator environment (see common/gtex_pool.py). Knobs in the episode record: n_queries, n_query_tissues (of
Lung, Thyroid, Adipose), n_candidates (contaminant tissues offered), n_ref (reference libraries per tissue),
fractions ("standard": 1-15% log-uniform, "low": 0.8-5%), max_contaminants (1 or 2), clean_frac.
Query and contaminant-source libraries are pre-screened in the pool to carry < 1% off-tissue signal; query,
reference and source donors are disjoint."""
import functools, pathlib, random, sys
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import gtex_pool as G
OUTPUT_FILE = "output/contamination.json"
REWARD_VERSION = 2
QT = ["Lung", "Thyroid", "Adipose"]
CT = ["Pancreas", "Esophagus", "Stomach", "Liver", "Testis", "Muscle", "Skin"]
FRAC = {"standard": (0.01, 0.15), "low": (0.008, 0.05)}

@functools.lru_cache(maxsize=32)
def _plan(base_id, split, n_queries, n_query_tissues, n_candidates, n_ref, fractions, max_contaminants, clean_frac):
    rng = np.random.default_rng(G.seed(HERE, split, base_id + "|plan"))
    S = G.samples(); S = S[S.pool == ("test" if split.startswith("test") else "train")].drop_duplicates(["donor", "tissue"])
    qt = sorted(rng.choice(QT, n_query_tissues, replace=False).tolist()); ct = sorted(rng.choice(CT, n_candidates, replace=False).tolist())
    donors = list(rng.permutation(sorted(S.donor.unique()))); used = set()
    def take(tissue, n, clean):
        c = S[(S.tissue == tissue) & ~S.donor.isin(used) & ((S.offtissue < 0.01) if clean else True)]
        c = c.set_index("donor").loc[[d for d in donors if d in set(c.donor)]].reset_index().head(n)
        used.update(c.donor); return c.row.tolist()
    per = [n_queries // len(qt) + (i < n_queries % len(qt)) for i in range(len(qt))]
    queries = [(t, r) for t, k in zip(qt, per) for r in take(t, k, True)]
    sources = {t: take(t, 8, True) for t in ct}
    refs = {t: take(t, n_ref, False) for t in qt + ct}
    lo, hi = FRAC[fractions]; truth = []
    for t, r in queries:
        u = rng.random(); nc = 0 if u < clean_frac else (1 if (max_contaminants == 1 or u < clean_frac + (1 - clean_frac) * 0.7) else 2)
        srcs = rng.choice(ct, nc, replace=False).tolist(); fr = np.exp(rng.uniform(np.log(lo), np.log(hi), nc)).round(4).tolist()
        truth.append({"tissue": t, "row": int(r), "contaminants": [(c, int(sources[c][rng.integers(len(sources[c]))]), f) for c, f in zip(srcs, fr)]})
    order = rng.permutation(len(truth)).tolist()
    return {"qt": qt, "ct": ct, "truth": [truth[i] for i in order], "refs": refs}

def plan(ep):
    return _plan(ep.get("base_id", ep["episode_id"]), ep["split"], ep["n_queries"], ep["n_query_tissues"], ep["n_candidates"], ep["n_ref"],
                 ep["fractions"], ep["max_contaminants"], ep["clean_frac"])

@functools.lru_cache(maxsize=64)
def _ids(episode_id, split, nq, nr):
    r = random.Random(G.seed(HERE, split, episode_id + "|ids"))
    q = r.sample(range(1, 1000), nq); rf = r.sample(range(1, 10000), nr)
    return [f"Q{x:03d}" for x in q], [f"R{x:04d}" for x in rf]

def ids(ep):
    p = plan(ep); return _ids(ep["episode_id"], ep["split"], len(p["truth"]), sum(len(v) for v in p["refs"].values()))

def key_for(ep):
    p = plan(ep); qid, _ = ids(ep)
    return {"samples": [{"sample_id": s, "contaminants": {G.TISSUE_NAMES[c]: f for c, _, f in x["contaminants"]}} for s, x in zip(qid, p["truth"])],
            "candidate_contaminants": [G.TISSUE_NAMES[c] for c in p["ct"]]}

def key_in_episode_ids(ep, key): return {"samples": key["samples"]}

def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "relabel": True, "hide_symbols": r.random() < 0.3}

def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    p = plan(ep); v = ep.get("variant") or {}; qid, rid = ids(ep)
    rng = np.random.default_rng(G.seed(HERE, ep["split"], ep["episode_id"] + "|reads"))
    gidx = G.expressed(p["qt"] + p["ct"]); mats = []
    for x in p["truth"]:
        q = G.library(x["tissue"], x["row"])[gidx]; N = int(q.sum() * 0.8); fs = sum(f for _, _, f in x["contaminants"])
        out = rng.binomial(q, (1 - fs) * N / q.sum())
        for c, r, f in x["contaminants"]:
            w = G.library(c, r)[gidx]; out = out + rng.binomial(w, min(1.0, f * N / w.sum()))
        mats.append(out)
    Q = np.column_stack(mats)
    rt = [t for t in p["qt"] + p["ct"] for _ in p["refs"][t]]
    R = np.column_stack([rng.binomial(G.library(t, r)[gidx], 0.9) for t in p["qt"] + p["ct"] for r in p["refs"][t]])
    rperm = rng.permutation(R.shape[1]); R = R[:, rperm]; rt = [rt[i] for i in rperm]
    nz = (Q.sum(1) + R.sum(1)) > 0; hs = v.get("hide_symbols", False)
    G.write_counts(work / "data/query_counts.tsv.gz", Q[nz], qid, gidx[nz], hide_symbols=hs)
    G.write_counts(work / "data/reference_counts.tsv.gz", R[nz], rid, gidx[nz], hide_symbols=hs)
    pd.DataFrame({"sample_id": qid, "tissue": [G.TISSUE_NAMES[x["tissue"]] for x in p["truth"]]}).to_csv(work / "data/query_samples.tsv", sep="\t", index=False)
    pd.DataFrame({"sample_id": rid, "tissue": [G.TISSUE_NAMES[t] for t in rt]}).to_csv(work / "data/reference_samples.tsv", sep="\t", index=False)
    nref = sorted({len(v_) for v_ in p["refs"].values()})
    t = (HERE / "instruction_template.md").read_text()
    names = [G.TISSUE_NAMES[c] for c in p["ct"]]
    rep = {"{QUERY_TISSUES}": ", ".join(G.TISSUE_NAMES[x] for x in p["qt"]), "{N_Q}": str(len(qid)),
           "{N_REF}": str(nref[0]) if len(nref) == 1 else f"{nref[0]}-{nref[-1]}", "{N_T}": str(len(p["qt"]) + len(p["ct"])),
           "{CANDIDATES}": "; ".join(names), "{EXAMPLE}": names[0], "{GENE_COLS}": "`gene_id`" if hs else "`gene_id`, `gene_symbol`"}
    for a, b in rep.items(): t = t.replace(a, b)
    (work / "instruction.md").write_text(t)
    return work

def reward(ep, answer, key):
    """v2 (after the reward-hacking audit): v1 averaged per-library scores, so a clean library reported clean earned full
    credit and "everything clean" scored ~0.37. v2 scores (library, tissue) contamination calls:
      reward = 0.5 * detection F1 over calls + 0.5 * fraction accuracy over true calls x detection precision.
    A call counts when its fraction is >= 0.5%. A fraction is right within max(1 point, 25% of the true value).
    False calls on clean libraries lower precision; missing libraries count as calling nothing."""
    if not isinstance(answer, dict) or not isinstance(answer.get("samples"), list): return {"reward": 0.0, "error": "no 'samples' list"}
    sub = {}
    for s in answer["samples"]:
        if isinstance(s, dict) and "sample_id" in s and isinstance(s.get("contaminants", {}), dict): sub[str(s["sample_id"])] = s.get("contaminants", {})
    if not sub: return {"reward": 0.0, "n_reported": 0, "n_queries": len(key["samples"])}
    true, pred = {}, {}
    for s in key["samples"]:
        for t, f in s["contaminants"].items(): true[(s["sample_id"], t)] = f
        for t, f in sub.get(s["sample_id"], {}).items():
            try:
                if float(f) >= 0.005: pred[(s["sample_id"], str(t))] = float(f)
            except Exception: pass
    tp = len(set(true) & set(pred))
    if not true: return {"reward": 1.0 if not pred else 0.0, "n_true_calls": 0, "n_pred_calls": len(pred)}
    prec = tp / len(pred) if pred else 0.0; rec = tp / len(true); f1 = 2 * prec * rec / (prec + rec) if tp else 0.0
    frac = sum(abs(pred.get(k, -1) - f) <= max(0.01, 0.25 * f) for k, f in true.items()) / len(true)
    det = sum({t for (q, t) in pred if q == s["sample_id"]} == set(s["contaminants"]) for s in key["samples"]) / len(key["samples"])
    return {"reward": 0.5 * f1 + 0.5 * frac * prec, "detection_f1": f1, "precision": prec, "recall": rec, "fraction_ok": frac,
            "library_exact": det, "n_reported": sum(s["sample_id"] in sub for s in key["samples"]), "n_queries": len(key["samples"])}
