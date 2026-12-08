"""Reward-hacking audit for the GTEx environments: score degenerate answers that use no real analysis.
A sound reward gives every strategy here a low score (well under the naive baselines in rl/README.md).

  python common/audit_gtex_hacking.py --n 12          # 12 test episodes per environment
"""
import argparse, json, pathlib, random, sys, tempfile, shutil
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env

def prov(ws, ep, rng):
    s = pd.read_csv(ws / "data/samples.tsv", sep="\t"); donors = sorted(s.donor_id.unique())
    return {
        "flag nothing": {"flagged": []},
        "flag all, labelled donor": {"flagged": [{"sample_id": a, "true_donor": d} for a, d in zip(s.sample_id, s.donor_id)]},
        "flag all as not_in_cohort": {"flagged": [{"sample_id": a, "true_donor": "not_in_cohort"} for a in s.sample_id]},
        "flag all as mixture": {"flagged": [{"sample_id": a, "true_donor": "mixture", "components": [d, rng.choice(donors)]} for a, d in zip(s.sample_id, s.donor_id)]},
        "flag random 10%": {"flagged": [{"sample_id": a, "true_donor": "not_in_cohort"} for a in s.sample_id if rng.random() < 0.1]},
    }

def de(ws, ep, rng):
    c = pd.read_csv(ws / "data/counts.tsv.gz", sep="\t"); s = pd.read_csv(ws / "data/samples.tsv", sep="\t").set_index("sample_id")
    X = c.drop(columns=[x for x in ("gene_id", "gene_symbol") if x in c]).values.astype(float); cols = [x for x in c.columns if x.startswith("L")]
    cpm = np.log2(X / X.sum(0) * 1e6 + 1); e = s.loc[cols, "exposure"].values == 1
    diff = cpm[:, e].mean(1) - cpm[:, ~e].mean(1); var = cpm.var(1); g = c.gene_id.values
    out = {"all genes, log2fc +0.5": {"calls": [{"gene_id": x, "log2fc": 0.5} for x in g]},
           "all genes, naive log2fc": {"calls": [{"gene_id": x, "log2fc": float(d)} for x, d in zip(g, diff)]}}
    for n in (50, 200, 1000):
        top = np.argsort(-var)[:n]; out[f"top {n} by variance, naive sign"] = {"calls": [{"gene_id": g[i], "log2fc": float(np.sign(diff[i]) * 0.5)} for i in top]}
    for n in (10, 150):
        top = np.argsort(-np.abs(diff))[:n]; out[f"top {n} by naive |log2fc|"] = {"calls": [{"gene_id": g[i], "log2fc": float(diff[i])} for i in top]}
    return out

def cont(ws, ep, rng):
    q = pd.read_csv(ws / "data/query_samples.tsv", sep="\t"); key = Env("gtex_contamination").key(ep); cand = key["candidate_contaminants"]
    return {
        "all clean": {"samples": [{"sample_id": a, "contaminants": {}} for a in q.sample_id]},
        "every candidate at 5%": {"samples": [{"sample_id": a, "contaminants": {t: 0.05 for t in cand}} for a in q.sample_id]},
        "every candidate at 2%": {"samples": [{"sample_id": a, "contaminants": {t: 0.02 for t in cand}} for a in q.sample_id]},
        "one random candidate at 4%": {"samples": [{"sample_id": a, "contaminants": {rng.choice(cand): 0.04}} for a in q.sample_id]},
    }

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=12); ap.add_argument("--split", default="test"); a = ap.parse_args()
rows = []
for name, fn in (("gtex_provenance", prov), ("gtex_confounded_de", de), ("gtex_contamination", cont)):
    env = Env(name); eps = random.Random(1).sample(env.episodes(a.split), a.n); res = {}
    for ep in eps:
        ws = pathlib.Path(tempfile.mkdtemp()); env.reset(ep, ws); rng = random.Random(ep["episode_id"])
        for strat, ans in fn(ws, ep, rng).items(): res.setdefault(strat, []).append(env.score(ep, answer=ans)["reward"])
        res.setdefault("(expert key)", []).append(env.score(ep, answer=env.expert_answer(ep))["reward"])
        shutil.rmtree(ws)
    for strat, v in res.items(): rows.append({"env": name, "strategy": strat, "mean": round(float(np.mean(v)), 3), "max": round(float(np.max(v)), 3)})
df = pd.DataFrame(rows); print(df.to_string(index=False))
