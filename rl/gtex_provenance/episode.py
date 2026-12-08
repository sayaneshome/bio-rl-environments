"""GTEx sample provenance episodes: find misattributed libraries in a multi-tissue cohort, with no genotypes.

Generator environment: each episode is built on demand from the GTEx pool (rl/gtex_pool/) and a seed
(common/gtex_pool.py). Knobs in the episode record: n_donors, n_tissues, n_errors (misattributed libraries) and
profile (mix of error types). The planted answer depends only on the base episode; IDs, library order and
read down-sampling are redrawn per variant.

Error types: within-tissue donor swaps (same or opposite sex), a library from a donor outside the cohort (same
or opposite sex), a re-sequenced copy of another cohort donor's library, and two-donor mixtures (second donor
15-40%, same or opposite sex)."""
import functools, json, pathlib, random, sys
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import gtex_pool as G
OUTPUT_FILE = "output/provenance.json"
REWARD_VERSION = 1
TISSUES = ["Whole", "Muscle", "Skin", "Adipose", "Thyroid"]
TYPES = ["swap_opp", "outside_opp", "mixture_opp", "duplicate", "swap_same", "outside_same", "mixture_same"]
PROFILES = {"opposite_sex": [4, 3, 2, 1, 1, 0, 0], "mixed": [2, 2, 1, 1, 2, 2, 1], "same_sex": [1, 0, 0, 2, 4, 3, 2]}
WEIGHT = {"swap_opp": 1, "outside_opp": 1, "mixture_opp": 2, "duplicate": 2, "swap_same": 3, "outside_same": 3, "mixture_same": 4}

def _pool(split): return "test" if split.startswith("test") else "train"

@functools.lru_cache(maxsize=64)
def _plan(base_id, split, n_donors, n_tissues, n_errors, profile):
    rng = np.random.default_rng(G.seed(HERE, split, base_id + "|plan"))
    S = G.samples()
    tissues = sorted(rng.choice(TISSUES, n_tissues, replace=False).tolist())
    ok = S[S.tissue.isin(tissues) & (S.opp_sex <= 0.02) & (S.pool == _pool(split))].drop_duplicates(["donor", "tissue"])
    row = {(d, t): r for d, t, r in zip(ok.donor, ok.tissue, ok.row)}
    sex = dict(zip(S.donor, S.sex)); age = dict(zip(S.donor, S.age))
    cnt = ok.groupby("donor").tissue.nunique(); elig = sorted(cnt[cnt == n_tissues].index)
    cohort = [str(x) for x in rng.choice(elig, n_donors, replace=False)]
    outside = sorted(set(ok.donor) - set(cohort))
    src = {(d, t): ("lib", d) for d in cohort for t in tissues}
    truth = []; used = set(); left = n_errors; w = np.array(PROFILES[profile], float)
    def pick(cond, pool=None):
        cand = [d for d in (pool or cohort) if d not in used and cond(d)]
        d = cand[rng.integers(len(cand))]; used.add(d); return d
    kinds = []
    while left > 0:
        p = w.copy()
        if left == 1: p[[TYPES.index("swap_opp"), TYPES.index("swap_same")]] = 0
        if p.sum() == 0: p = np.array([0, 1, 1, 1, 0, 1, 1], float)
        k = TYPES[rng.choice(len(TYPES), p=p / p.sum())]; kinds.append(k); left -= 2 if k.startswith("swap") else 1
    for k in kinds:
        t = tissues[rng.integers(n_tissues)]; a = pick(lambda d: True)
        same = k.endswith("same") or k == "duplicate"
        cond = (lambda d: sex[d] == sex[a]) if same else (lambda d: sex[d] != sex[a])
        if k.startswith("swap"):
            b = pick(cond); src[(a, t)], src[(b, t)] = ("lib", b), ("lib", a)
            truth += [{"donor": a, "tissue": t, "kind": k, "true": b}, {"donor": b, "tissue": t, "kind": k, "true": a}]
        elif k.startswith("outside"):
            o = pick(lambda d: cond(d) and (d, t) in row, outside); src[(a, t)] = ("lib", o)
            truth.append({"donor": a, "tissue": t, "kind": k, "true": "not_in_cohort"})
        elif k == "duplicate":
            c = pick(cond); src[(a, t)] = ("lib", c)
            truth.append({"donor": a, "tissue": t, "kind": k, "true": c})
        else:
            c = pick(cond); f = float(rng.uniform(0.15, 0.40)); src[(a, t)] = ("mix", a, c, f)
            truth.append({"donor": a, "tissue": t, "kind": k, "true": "mixture", "components": sorted([a, c]), "fraction": round(f, 3)})
    return {"tissues": tissues, "cohort": cohort, "src": src, "truth": truth, "row": row,
            "sex": {d: sex[d] for d in cohort}, "age": {d: age[d] for d in cohort}}

def plan(ep):
    return _plan(ep.get("base_id", ep["episode_id"]), ep["split"], ep["n_donors"], ep["n_tissues"], ep["n_errors"], ep["profile"])

@functools.lru_cache(maxsize=64)
def _ids(episode_id, split, n_donors, n_tissues, base_args):
    p = _plan(*base_args); rng = random.Random(G.seed(HERE, split, episode_id + "|ids"))
    perm = list(p["cohort"]); rng.shuffle(perm); anon = {d: f"D{i + 1:03d}" for i, d in enumerate(perm)}
    order = [(d, t) for d in p["cohort"] for t in p["tissues"]]; rng.shuffle(order)
    sid = {o: f"S{i + 1:04d}" for i, o in enumerate(order)}
    return anon, order, sid

def ids(ep):
    b = (ep.get("base_id", ep["episode_id"]), ep["split"], ep["n_donors"], ep["n_tissues"], ep["n_errors"], ep["profile"])
    return _ids(ep["episode_id"], ep["split"], ep["n_donors"], ep["n_tissues"], b)

def key_for(ep):
    p = plan(ep); anon, order, sid = ids(ep); out = []
    for x in p["truth"]:
        f = {"sample_id": sid[(x["donor"], x["tissue"])], "true_donor": anon.get(x["true"], x["true"])}
        if x["true"] == "mixture": f["components"] = sorted(anon[c] for c in x["components"])
        out.append(f)
    return {"flagged": sorted(out, key=lambda f: f["sample_id"])}

def key_in_episode_ids(ep, key): return key

def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "relabel": True, "hide_symbols": r.random() < 0.3, "drop_sex": r.random() < 0.3, "drop_age": r.random() < 0.5}

def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    p = plan(ep); anon, order, sid = ids(ep); v = ep.get("variant") or {}
    rng = np.random.default_rng(G.seed(HERE, ep["split"], ep["episode_id"] + "|reads"))
    gidx = G.expressed(p["tissues"]); mats = []
    for d, t in order:
        s = p["src"][(d, t)]
        if s[0] == "lib":
            x = G.library(t, p["row"][(s[1], t)])[gidx]; x = rng.binomial(x, 0.85)
        else:
            _, a, c, f = s; x = G.library(t, p["row"][(a, t)])[gidx]; y = G.library(t, p["row"][(c, t)])[gidx]; n = x.sum()
            x = rng.binomial(x, (1 - f) * 0.85) + rng.binomial(y, min(1.0, f * 0.85 * n / y.sum()))
        mats.append(x)
    M = np.column_stack(mats); nz = M.sum(1) > 0
    G.write_counts(work / "data/counts.tsv.gz", M[nz], [sid[o] for o in order], gidx[nz], hide_symbols=v.get("hide_symbols", False))
    pd.DataFrame([(sid[o], anon[o[0]], G.TISSUE_NAMES[o[1]]) for o in order], columns=["sample_id", "donor_id", "tissue"]).to_csv(work / "data/samples.tsv", sep="\t", index=False)
    don = pd.DataFrame({"donor_id": [anon[d] for d in p["cohort"]], "sex": [p["sex"][d] for d in p["cohort"]], "age_bracket": [p["age"][d] for d in p["cohort"]]}).sort_values("donor_id")
    dcols = ["donor_id"] + (["sex"] if not v.get("drop_sex") else []) + (["age_bracket"] if not v.get("drop_age") else [])
    don[dcols].to_csv(work / "data/donors.tsv", sep="\t", index=False)
    t = (HERE / "instruction_template.md").read_text()
    rep = {"{N_TISSUES}": str(len(p["tissues"])), "{TISSUES}": ", ".join(G.TISSUE_NAMES[x] for x in p["tissues"]), "{N_DONORS}": str(len(p["cohort"])),
           "{N_LIB}": str(len(order)), "{GENE_COLS}": "`gene_id`" if v.get("hide_symbols") else "`gene_id`, `gene_symbol`",
           "{DONOR_COLS}": ", ".join(f"`{c}`" for c in dcols) + ("; recorded sex is not available in this episode" if v.get("drop_sex") else "")}
    for a, b in rep.items(): t = t.replace(a, b)
    (work / "instruction.md").write_text(t)
    return work

def reward(ep, answer, key):
    if not isinstance(answer, dict) or not isinstance(answer.get("flagged"), list):
        return {"reward": 0.0, "error": "no 'flagged' list"}
    sub = {}
    for f in answer["flagged"]:
        if isinstance(f, dict) and "sample_id" in f: sub[str(f["sample_id"])] = f
    truth = {k["sample_id"]: k for k in key["flagged"]}; score = 0.0; exact = 0
    for s, k in truth.items():
        if s not in sub: continue
        f = sub[s]; ok = f.get("true_donor") == k["true_donor"]
        if ok and k["true_donor"] == "mixture": ok = sorted(map(str, f.get("components") or [])) == sorted(k["components"])
        score += 1 if ok else 0.5; exact += ok
    fp = len(set(sub) - set(truth)); denom = len(truth) + fp
    return {"reward": score / denom if denom else 1.0, "n_misattributed": len(truth), "found": sum(s in sub for s in truth),
            "exact": exact, "false_flags": fp}
