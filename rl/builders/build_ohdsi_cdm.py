"""Build the synthetic OMOP population used by the OHDSI outcome reward.

    python rl/builders/build_ohdsi_cdm.py            # writes rl/ohdsi_phenotypes/keys/synthetic_cdm.npz

The population is built from the expert concept sets (train and test), so it is grader data: it lives in
keys/ (private) and is never copied into a workspace. Generative assumptions: see
rl/ohdsi_phenotypes/docs/outcome_reward.md. Deterministic (fixed seed)."""
import json, pathlib, sys, collections
import numpy as np, pandas as pd
RL = pathlib.Path(__file__).resolve().parent.parent
E = RL / "ohdsi_phenotypes"; sys.path.insert(0, str(E)); import vocab_lib
SEED = 20261206
N_BACKGROUND = 150_000          # general population
N_CASES = 400                   # true cases per phenotype
N_LOOKALIKE = 150               # people with a near-miss condition per phenotype
BG_CODES = 4                    # mean extra condition codes per person (Poisson + 1)
CASE_CODES = 1.0                # mean extra specific codes per case (Poisson + 1)
P_PARENT = 0.4                  # case also coded with a nonspecific parent
P_SIBLING = 0.15                # case also carries a look-alike sibling code (miscoding / comorbidity)
P_COMORBID = 0.15               # case also carries a code of another phenotype

def main():
    rng = np.random.default_rng(SEED)
    con, up = vocab_lib.load(E / "data")
    con["concept_id"] = con.concept_id.astype(int)
    rc = dict(zip(con.concept_id, con.record_count.fillna(0).clip(lower=0) + 1))
    anc = pd.read_csv(E / "data/vocab_ancestry.tsv.gz", sep="\t")
    n_desc = anc.ancestor_id.value_counts().to_dict()
    down = collections.defaultdict(list)
    for d, a in zip(anc.descendant_id.values, anc.ancestor_id.values): down[int(a)].append(int(d))
    keys = {**json.load(open(E / "keys/train_keys.json")), **json.load(open(E / "keys/test_keys.json"))}
    cond = con[con.domain_id == "Condition"]
    bg_ids = cond.concept_id.values; bg_p = cond.concept_id.map(rc).values.astype(float); bg_p /= bg_p.sum()
    def draw(ids, k):
        ids = np.asarray(sorted(ids)); p = np.array([rc.get(i, 1) for i in ids], float); p /= p.sum()
        return rng.choice(ids, size=k, p=p)
    persons = []                      # list of int arrays (codes per person)
    # background population
    nb = rng.poisson(BG_CODES, N_BACKGROUND) + 1
    flat = rng.choice(bg_ids, size=nb.sum(), p=bg_p); persons += np.split(flat, np.cumsum(nb)[:-1])
    pheno_codes = {pid: sorted(set(map(int, k["expanded"]))) for pid, k in sorted(keys.items())}
    pids = sorted(pheno_codes)
    meta = []
    for pid in pids:
        S = set(pheno_codes[pid])
        # nonspecific parents: closest ancestors (fewest descendants) of expert codes that lie outside the set
        par = collections.Counter()
        for c in S:
            outs = [a for a in up.get(c, ()) if a not in S]
            if outs: par[min(outs, key=lambda a: n_desc.get(a, 0))] += rc.get(c, 1)
        parents = [a for a, _ in par.most_common(5)]
        sibs = sorted({d for a in parents for d in down.get(a, ()) if d not in S and d not in parents})
        n_case_codes = rng.poisson(CASE_CODES, N_CASES) + 1
        for i in range(N_CASES):
            codes = list(draw(S, n_case_codes[i]))
            if parents and rng.random() < P_PARENT: codes.append(parents[rng.integers(len(parents))])
            if sibs and rng.random() < P_SIBLING: codes += list(draw(sibs, 1))
            if rng.random() < P_COMORBID:
                o = pids[rng.integers(len(pids))]; codes += list(draw(pheno_codes[o], 1))
            codes += list(rng.choice(bg_ids, size=rng.poisson(BG_CODES), p=bg_p))
            persons.append(np.array(codes, dtype=np.int64))
        # look-alikes: a near-miss condition (sibling or nonspecific parent), never an expert code
        near = sibs or parents
        if near:
            for i in range(N_LOOKALIKE):
                codes = list(draw(near, 1 + rng.poisson(0.5)))
                if parents and rng.random() < 0.5: codes.append(parents[rng.integers(len(parents))])
                codes += list(rng.choice(bg_ids, size=rng.poisson(BG_CODES), p=bg_p))
                persons.append(np.array(codes, dtype=np.int64))
        meta.append((pid, len(parents), len(sibs)))
    lens = np.array([len(p) for p in persons]); codes = np.concatenate(persons).astype(np.int32)
    person = np.repeat(np.arange(len(persons), dtype=np.int32), lens)
    # one row per (person, code): duplicates add nothing to "at least one occurrence"
    pc = np.unique(np.stack([person, codes], 1), axis=0)
    out = E / "keys/synthetic_cdm.npz"
    np.savez_compressed(out, person=pc[:, 0], code=pc[:, 1], n_persons=np.int64(len(persons)), seed=np.int64(SEED))
    print(f"persons {len(persons):,} | person-code rows {len(pc):,} | {out.stat().st_size/1e6:.1f} MB | "
          f"phenotypes {len(pids)} | with parents {sum(m[1]>0 for m in meta)} | with siblings {sum(m[2]>0 for m in meta)}")
if __name__ == "__main__": main()
