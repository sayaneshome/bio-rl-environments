"""Write the episode lists for the three GTEx generator environments, with difficulty tiers and naive baselines.

  python rl/builders/build_gtex_rl.py [--train 300] [--test 100] [--baseline-n 1000]

Knobs are drawn from a fixed public RNG; the planted answers come from each episode's seed (common/gtex_pool.py),
which for test episodes needs the private salt. Difficulty is a knob/plan score cut at the train tertiles.
baseline_reward is the naive method's reward on a sample of episodes (all episodes by default; null where not computed):
  provenance: recorded sex vs XIST / Y-gene expression only, mismatches flagged as not_in_cohort;
  confounded DE: linear model with the recorded covariates only, BH 5%;
  contamination: NNLS of each query on median reference profiles of all tissues, every fraction >= 0.005 reported.
"""
import argparse, json, pathlib, random, shutil, sys, tempfile, time
import numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import nnls
RL = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RL))
from common.env import Env

# ---------------- naive baselines (operate on a workspace) ----------------
def naive_provenance(w):
    c = pd.read_csv(w / "data/counts.tsv.gz", sep="\t"); d = pd.read_csv(w / "data/donors.tsv", sep="\t").set_index("donor_id")
    s = pd.read_csv(w / "data/samples.tsv", sep="\t").set_index("sample_id")
    if "sex" not in d or "gene_symbol" not in c: return {"flagged": []}
    M = c.iloc[:, 2:].values.astype(float); C = M / M.sum(0) * 1e6; sym = list(c.gene_symbol)
    xv = C[sym.index("XIST")]; yv = C[[sym.index(g) for g in ["RPS4Y1", "DDX3Y", "KDM5D", "UTY", "EIF1AY"] if g in sym]].sum(0)
    male = yv / np.percentile(yv, 99) > xv / np.percentile(xv, 99)
    fl = [{"sample_id": sid, "true_donor": "not_in_cohort"} for sid, m in zip(c.columns[2:], male) if (d.sex[s.donor_id[sid]] == "male") != m]
    return {"flagged": fl}

def naive_de(w):
    c = pd.read_csv(w / "data/counts.tsv.gz", sep="\t"); s = pd.read_csv(w / "data/samples.tsv", sep="\t").set_index("sample_id").loc[c.columns[2:]]
    gc = 1 + ("gene_symbol" in c); M = c.iloc[:, gc:].values.astype(float); cpm = M / M.sum(0) * 1e6; keep = (cpm >= 2).mean(1) >= 0.5
    L = np.log2(cpm[keep] + 0.5); gid = c.gene_id.values[keep]; G_, n = L.shape
    cols = [np.ones(n), s.exposure.values.astype(float), (s.sex == "male").values.astype(float), s.age_bracket.str[:2].astype(float).values]
    for x in ("RIN", "exonic_rate"):
        if x in s: cols.append(s[x].values.astype(float))
    X = np.column_stack(cols); B = np.linalg.lstsq(X, L.T, rcond=None)[0]; r = L.T - X @ B; df = n - X.shape[1]
    se = np.sqrt((r ** 2).sum(0) / df * np.linalg.inv(X.T @ X)[1, 1]); p = 2 * stats.t.sf(abs(B[1] / se), df)
    o = np.argsort(p); q = np.empty(G_); q[o] = np.minimum(1, np.minimum.accumulate((p[o] * G_ / np.arange(1, G_ + 1))[::-1])[::-1])
    return {"calls": [{"gene_id": g, "log2fc": float(b)} for g, b, qq in zip(gid, B[1], q) if qq < 0.05]}

def naive_contamination(w):
    q = pd.read_csv(w / "data/query_counts.tsv.gz", sep="\t"); r = pd.read_csv(w / "data/reference_counts.tsv.gz", sep="\t")
    qs = pd.read_csv(w / "data/query_samples.tsv", sep="\t").set_index("sample_id"); rs = pd.read_csv(w / "data/reference_samples.tsv", sep="\t").set_index("sample_id")
    gc = 1 + ("gene_symbol" in q); R = r.iloc[:, gc:].values.astype(float); R = R / R.sum(0) * 1e6; rt = rs.loc[r.columns[gc:]].tissue.values
    tis = list(dict.fromkeys(rt)); P = np.column_stack([np.median(R[:, rt == t], 1) for t in tis]); g = np.where(P.max(1) > 10)[0]
    Q = q.iloc[:, gc:].values.astype(float); Q = Q / Q.sum(0) * 1e6; out = []
    for j, sid in enumerate(q.columns[gc:]):
        a, _ = nnls(P[g], Q[g, j]); a = a / a.sum(); own = qs.tissue[sid]
        out.append({"sample_id": sid, "contaminants": {t: round(float(x), 4) for t, x in zip(tis, a) if t != own and x >= 0.005}})
    return {"samples": out}

NAIVE = {"gtex_provenance": naive_provenance, "gtex_confounded_de": naive_de, "gtex_contamination": naive_contamination}

# ---------------- knobs and difficulty ----------------
def knobs(name, r):
    if name == "gtex_provenance":
        return {"n_donors": r.randint(30, 60), "n_tissues": r.choice([3, 4, 5]), "n_errors": 0 if r.random() < 0.08 else r.randint(1, 10),
                "profile": r.choice(["opposite_sex", "mixed", "same_sex"])}
    if name == "gtex_confounded_de":
        return {"n_samples": r.randint(100, 190), "confounding": r.choices(["none", "moderate", "strong"], [0.2, 0.4, 0.4])[0],
                "n_de": r.randint(40, 200), "effect": r.choice(["small", "medium", "large"]), "frac_confounded": round(r.uniform(0, 0.5), 2)}
    return {"n_queries": r.randint(30, 60), "n_query_tissues": r.choice([1, 2, 3]), "n_candidates": r.randint(4, 7), "n_ref": r.choice([5, 10, 15, 20]),
            "fractions": r.choices(["standard", "low"], [0.65, 0.35])[0], "max_contaminants": r.choice([1, 2]), "clean_frac": round(r.uniform(0.25, 0.5), 2)}

def score(name, env, ep):
    if name == "gtex_provenance":
        p = env.mod.plan(ep); W = env.mod.WEIGHT
        kinds = [x["kind"] for x in p["truth"]]
        return (np.mean([W[k] for k in kinds]) if kinds else 1.5) + 0.75 * (5 - ep["n_tissues"]) + (ep["n_donors"] - 30) / 30
    if name == "gtex_confounded_de":
        return {"none": 0, "moderate": 1, "strong": 2}[ep["confounding"]] + {"large": 0, "medium": 0.7, "small": 1.4}[ep["effect"]] + 2 * ep["frac_confounded"] + (190 - ep["n_samples"]) / 90
    return 1.5 * (ep["fractions"] == "low") + 0.5 * (ep["max_contaminants"] == 2) + (20 - ep["n_ref"]) / 15 + 0.5 * (ep["n_candidates"] - 4) / 3

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--train", type=int, default=300); ap.add_argument("--test", type=int, default=100)
    ap.add_argument("--baseline-n", type=int, default=1000); ap.add_argument("--envs", default=",".join(NAIVE)); a = ap.parse_args()
    for name in a.envs.split(","):
        env = Env(name); short = name.replace("gtex_", "").replace("confounded_de", "de").replace("contamination", "ct").replace("provenance", "prov")
        r = random.Random(f"knobs|{name}"); eps = []
        for split, n in (("train", a.train), ("test", a.test)):
            for i in range(n): eps.append({"episode_id": f"gtex-{short}-{split}-{i:04d}", "split": split, **knobs(name, r)})
        for ep in eps:
            ep["difficulty_score"] = round(float(score(name, env, ep)), 3)
            if name == "gtex_contamination": ep["n_queries_actual"] = len(env.key(ep)["samples"])
            if name == "gtex_provenance": ep["n_misattributed"] = len(env.key(ep)["flagged"])
        cut = np.percentile([e["difficulty_score"] for e in eps if e["split"] == "train"], [33.3, 66.7])
        for ep in eps: ep["difficulty"] = "easy" if ep["difficulty_score"] <= cut[0] else ("medium" if ep["difficulty_score"] <= cut[1] else "hard"); ep["baseline_reward"] = None
        rs = random.Random(f"baseline|{name}")
        for split, k in (("train", a.baseline_n), ("test", a.baseline_n // 2)):
            for ep in rs.sample([e for e in eps if e["split"] == split], min(k, sum(e["split"] == split for e in eps))):
                t = time.time(); w = pathlib.Path(tempfile.mkdtemp()); env.reset(ep, w)
                try: ep["baseline_reward"] = round(env.score(ep, answer=NAIVE[name](w))["reward"], 4)
                except Exception as e: print("baseline failed", ep["episode_id"], e)
                shutil.rmtree(w); print(name, ep["episode_id"], ep["difficulty"], ep["baseline_reward"], f"{time.time() - t:.1f}s", flush=True)
        (env.dir / "episodes").mkdir(exist_ok=True)
        for split in ("train", "test"):
            with open(env.dir / f"episodes/{split}.jsonl", "w") as f:
                for ep in eps:
                    if ep["split"] == split: f.write(json.dumps(ep) + "\n")
        b = pd.DataFrame([e for e in eps if e["baseline_reward"] is not None])
        print(name, {s: sum(e["split"] == s for e in eps) for s in ("train", "test")}, "baseline by difficulty:", b.groupby("difficulty").baseline_reward.mean().round(3).to_dict(), "mean", round(b.baseline_reward.mean(), 3))

if __name__ == "__main__": main()
