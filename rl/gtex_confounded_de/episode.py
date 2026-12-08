"""GTEx confounded differential-expression episodes: call genes that respond to a simulated medication exposure in
post-mortem lung, when exposure is confounded with unrecorded death circumstances (ventilator vs fast death) and
ischemic time.

Generator environment (see common/gtex_pool.py). Knobs in the episode record: n_samples, confounding
("none" | "moderate" | "strong"), n_de (planted responder genes), effect ("small" | "medium" | "large" log2FC range)
and frac_confounded (share of responders drawn from the genes that also track the hidden variables).
Effects are planted by binomial thinning of real counts (Gerard 2020 style)."""
import functools, pathlib, random, sys
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import gtex_pool as G
OUTPUT_FILE = "output/de_results.tsv"
REWARD_VERSION = 2
CONF = {"none": (0.0, 0.0), "moderate": (4.0, 1.0), "strong": (10.0, 2.5)}
EFFECT = {"small": (0.3, 0.6), "medium": (0.4, 0.8), "large": (0.6, 1.2)}

@functools.lru_cache(maxsize=32)
def _plan(base_id, split, n_samples, confounding, n_de, effect, frac_confounded):
    rng = np.random.default_rng(G.seed(HERE, split, base_id + "|plan"))
    S = G.samples(); pool = "test" if split.startswith("test") else "train"
    L = S[(S.tissue == "Lung") & S.hardy.notna() & S.RIN.notna() & S.ischemic_min.notna() & (S.pool == pool)]
    L = L.iloc[np.sort(rng.choice(len(L), min(n_samples, len(L)), replace=False))]
    vent = (L.hardy.values == 0).astype(float); isch = L.ischemic_min.values.astype(float)
    cv, ci = CONF[confounding]
    lin = -0.3 + cv * (vent - vent.mean()) + ci * (isch - isch.mean()) / isch.std()
    for _ in range(50):
        E = (rng.random(len(L)) < 1 / (1 + np.exp(-lin))).astype(int)
        if 0.2 <= E.mean() <= 0.8: break
    Y = np.asarray(G.counts("Lung")[L.row.values], dtype=float).T          # genes x samples
    cpm = Y / Y.sum(0) * 1e6; expr = np.where((cpm >= 2).mean(1) >= 0.5)[0]
    Lb = np.log2(cpm[expr] + 0.5); tv = np.abs(np.corrcoef(np.column_stack([vent, Lb.T]).T)[0, 1:])
    top = np.argsort(-tv)[:1000]; rest = np.setdiff1d(np.arange(len(expr)), top)
    nc = int(round(n_de * frac_confounded))
    de = np.concatenate([rng.choice(top, nc, replace=False), rng.choice(rest, n_de - nc, replace=False)])
    lo, hi = EFFECT[effect]; lfc = rng.uniform(lo, hi, n_de) * rng.choice([-1, 1], n_de)
    g = G.genes()
    return {"rows": L.row.values.tolist(), "E": E.tolist(), "de_idx": expr[de].tolist(), "lfc": lfc.round(3).tolist(),
            "confounder_responsive": [i < nc for i in range(n_de)],
            "gene_id": g.gene_id.values[expr[de]].tolist(),
            "meta": L[["sex", "age", "RIN", "seq_batch", "exonic_rate"]].reset_index(drop=True).to_dict("list"),
            "corr_exposure_ventilator": float(np.corrcoef(E, vent)[0, 1]) if vent.std() else 0.0}

def plan(ep):
    return _plan(ep.get("base_id", ep["episode_id"]), ep["split"], ep["n_samples"], ep["confounding"], ep["n_de"], ep["effect"], ep["frac_confounded"])

def key_for(ep):
    p = plan(ep)
    return {"de_genes": [{"gene_id": g, "log2fc": l, "confounder_responsive": c} for g, l, c in zip(p["gene_id"], p["lfc"], p["confounder_responsive"])],
            "corr_exposure_ventilator": round(p["corr_exposure_ventilator"], 3)}

def key_in_episode_ids(ep, key):
    return {"calls": [{"gene_id": k["gene_id"], "log2fc": k["log2fc"], "qvalue": 0.0} for k in key["de_genes"]]}

def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "relabel": True, "hide_symbols": r.random() < 0.3,
            "drop_columns": r.choice([[], [], ["exonic_rate"], ["RIN"], ["seq_batch", "exonic_rate"]])}

def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    p = plan(ep); v = ep.get("variant") or {}
    rng = np.random.default_rng(G.seed(HERE, ep["split"], ep["episode_id"] + "|reads"))
    Y = np.asarray(G.counts("Lung")[p["rows"]], dtype=np.int64).T; E = np.array(p["E"])
    for gi, l in zip(p["de_idx"], p["lfc"]):
        m = (E == 0) if l > 0 else (E == 1)
        Y[gi, m] = rng.binomial(Y[gi, m], 2.0 ** -abs(l))
    Y = rng.binomial(Y, 0.9); nz = np.where(Y.sum(1) > 0)[0]
    n = len(E); perm = rng.permutation(n); sid = [f"L{i + 1:03d}" for i in range(n)]
    m = p["meta"]
    cov = pd.DataFrame({"sample_id": sid, "exposure": E[perm], "sex": np.array(m["sex"])[perm], "age_bracket": np.array(m["age"])[perm],
                        "RIN": np.array(m["RIN"])[perm], "seq_batch": (pd.factorize(np.array(m["seq_batch"]))[0] + 1)[perm],
                        "exonic_rate": np.round(np.array(m["exonic_rate"], float), 4)[perm]})
    cov = cov.drop(columns=v.get("drop_columns", []))
    G.write_counts(work / "data/counts.tsv.gz", Y[nz][:, perm], sid, nz, hide_symbols=v.get("hide_symbols", False))
    cov.to_csv(work / "data/samples.tsv", sep="\t", index=False)
    t = (HERE / "instruction_template.md").read_text()
    rep = {"{N}": str(n), "{N_EXP}": str(int(E.sum())), "{N_UNEXP}": str(int(n - E.sum())),
           "{GENE_COLS}": "`gene_id`" if v.get("hide_symbols") else "`gene_id`, `gene_symbol`",
           "{SAMPLE_COLS}": ", ".join(f"`{c}`" for c in cov.columns) + " (`seq_batch` is the sequencing batch)" * ("seq_batch" in cov.columns)}
    for a, b in rep.items(): t = t.replace(a, b)
    (work / "instruction.md").write_text(t)
    return work

def load_answer(path):
    d = pd.read_csv(path, sep="\t")
    return {"calls": [{"gene_id": str(g), "log2fc": float(l)} for g, l in zip(d.gene_id, pd.to_numeric(d.log2fc, errors="coerce").fillna(0))]}

def reward(ep, answer, key):
    calls = (answer or {}).get("calls") if isinstance(answer, dict) else None
    if not calls: return {"reward": 0.0, "n_calls": 0}
    seen = {}
    for c in calls:
        try: seen.setdefault(str(c["gene_id"]), float(c["log2fc"]))
        except Exception: continue
    truth = {k["gene_id"]: k["log2fc"] for k in key["de_genes"]}; tp = 0; err = []
    for g, l in seen.items():
        if g in truth and np.sign(l) == np.sign(truth[g]): tp += 1; err.append(abs(l - truth[g]))
    prec = tp / max(len(seen), 1); rec = tp / len(truth); f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    acc = float(np.mean(np.array(err) < 0.15)) if err else 0.0
    # v2: the log2FC-accuracy term is gated by F1, so calling every gene earns no effect-size credit (reward-hacking audit)
    return {"reward": f1 * (0.8 + 0.2 * acc), "n_calls": len(seen), "tp": tp, "precision": prec, "recall": rec, "f1": f1, "lfc_ok": acc}
