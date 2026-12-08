"""OHDSI phenotype episodes: write the entry-event concept set for one phenotype.
Reward compares the EXPANDED code sets (expert vs agent) over one fixed OMOP hierarchy, so equivalent
expressions (a parent with descendants vs listing its children) score the same.
Variants keep the expert answer but change the surface: random concept IDs, shuffled rows, and optionally
no phenotype name, no record counts, or no hierarchy browser."""
import json, os, random, shutil, pathlib, sys, functools
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE)); import vocab_lib
_V = {}
def _vocab():
    if not _V:
        con, up = vocab_lib.load(HERE / "data")
        _V.update(con=con, up=up, U=set(con.concept_id.astype(int)), w=dict(zip(con.concept_id.astype(int), con.record_count.fillna(0).clip(lower=1))),
                  anc=pd.read_csv(HERE / "data/vocab_ancestry.tsv.gz", sep="\t"))
    return _V
def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "obfuscate_ids": True, "shuffle_rows": True, "hide_name": r.random() < 0.3,
            "drop_record_counts": r.random() < 0.3, "no_hierarchy": r.random() < 0.25}
@functools.lru_cache(maxsize=32)
def _id_map(episode_id):
    ids = sorted(_vocab()["U"]); r = random.Random(f"ids|{episode_id}")
    return dict(zip(ids, r.sample(range(10**7, 10**8), len(ids))))
REWARD_TEXT = {
    "outcome": ("Both your expression and the one expert phenotype authors wrote are expanded over the same hierarchy into the "
                "full set of codes they select. Each expanded set is then applied to a patient population: the people with at "
                "least one of its codes form its cohort.\n\nReward = 0.5 × agreement of the two cohorts (people in both / people "
                "in either) + 0.25 × overlap of the code sets (shared / union) + 0.25 × the code overlap weighted by how often "
                "each code is recorded in real data.\n\nEquivalent expressions score the same. A set that finds the same patients "
                "scores well even if it differs in rarely used codes; sets that are too broad pull in patients with look-alike "
                "conditions, and sets that are too narrow miss real cases."),
    "codes": ("Both your expression and the one expert phenotype authors wrote are expanded over the same hierarchy into the "
              "full set of codes they select. Reward = 0.5 × overlap of the code sets (shared / union) + 0.5 × the same overlap "
              "weighted by how often each code is recorded in real data. Equivalent expressions score the same."),
}
def _mode(ep): return ep.get("reward_mode") or os.environ.get("OHDSI_REWARD", "outcome")
def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    v = ep.get("variant") or {}; V = _vocab()
    con = V["con"].copy(); anc = V["anc"].copy()
    if v.get("obfuscate_ids"):
        m = _id_map(ep["episode_id"]); con["concept_id"] = con.concept_id.map(m)
        anc["descendant_id"] = anc.descendant_id.map(m); anc["ancestor_id"] = anc.ancestor_id.map(m)
    if v.get("drop_record_counts"): con["record_count"] = 0
    if v.get("shuffle_rows"):
        con = con.sample(frac=1, random_state=v["seed"]); anc = anc.sample(frac=1, random_state=v["seed"])
    con.to_csv(work / "data/vocab_concepts.tsv.gz", sep="\t", index=False, compression="gzip")
    if not v.get("no_hierarchy"): anc.to_csv(work / "data/vocab_ancestry.tsv.gz", sep="\t", index=False, compression="gzip")
    shutil.copy(HERE / "tools/vocab.py", work / "vocab.py"); shutil.copy(HERE / "vocab_lib.py", work / "vocab_lib.py")
    name = "(withheld: use the description)" if v.get("hide_name") else ep["name"]
    json.dump({"name": name, "description": ep["description"]}, open(work / "data/phenotype.json", "w"), indent=1)
    t = (HERE / "instruction_template.md").read_text().replace("{NAME}", "the phenotype in data/phenotype.json" if v.get("hide_name") else ep["name"])
    notes = []
    if v.get("no_hierarchy"): notes.append("- **No hierarchy file in this episode.** `parents`, `children`, `descendants` and `expand` are unavailable; decide `includeDescendants` from your knowledge of the vocabulary (mostly SNOMED CT).")
    if v.get("drop_record_counts"): notes.append("- Record counts are withheld in this episode (all shown as 0).")
    if v.get("obfuscate_ids"): notes.append("- Concept IDs in this episode are local to it; use only IDs from `data/vocab_concepts.tsv.gz`.")
    if notes: t = t.replace("## Output", "## Notes for this episode\n" + "\n".join(notes) + "\n\n## Output")
    if v.get("obfuscate_ids"): t = t.replace("317009", "12345678")
    t = t.replace("{REWARD}", REWARD_TEXT[_mode(ep)])
    (work / "instruction.md").write_text(t)
    return work
_CDM = {}
def _cdm():
    """Synthetic OMOP population (grader data, keys/synthetic_cdm.npz): one row per (person, condition code)."""
    if not _CDM:
        z = np.load(HERE / "keys/synthetic_cdm.npz"); o = np.argsort(z["code"], kind="stable")
        _CDM.update(code=z["code"][o], person=z["person"][o])
    return _CDM
def cohort(codes):
    """Persons with at least one occurrence of any code in `codes` (an expanded concept set)."""
    if not codes: return np.empty(0, dtype=np.int32)
    C = _cdm(); q = np.fromiter(codes, dtype=np.int64)
    return np.unique(C["person"][np.isin(C["code"], q)])
_EXPERT = {}
def _expert_cohort(key):
    k = key.get("library_cohort_id", id(key))
    if k not in _EXPERT: _EXPERT[k] = cohort(set(key["expanded"]))
    return _EXPERT[k]
def _parse(ep, answer):
    inv = {b: a for a, b in _id_map(ep["episode_id"]).items()} if (ep.get("variant") or {}).get("obfuscate_ids") else None
    items = []
    for it in (answer or {}).get("items", []):
        try:
            cid = int(it["concept_id"]); cid = inv.get(cid, -1) if inv is not None else cid
            items.append({"concept_id": cid, "includeDescendants": bool(it.get("includeDescendants", True)), "isExcluded": bool(it.get("isExcluded", False))})
        except Exception: continue
    return items
def reward(ep, answer, key):
    """Default ("outcome"): 0.5 x agreement of the cohorts the two concept sets select in a synthetic OMOP
    population (person-level Jaccard) + 0.25 x code-set overlap + 0.25 x record-weighted code overlap.
    Old reward ("codes"): 0.5 x code overlap + 0.5 x weighted overlap. Choose with ep["reward_mode"] or the
    environment variable OHDSI_REWARD."""
    V = _vocab(); items = _parse(ep, answer)
    got = vocab_lib.expand(items, V["U"], V["up"]) if items else set(); want = set(key["expanded"])
    inter, union = got & want, got | want
    j = len(inter) / len(union) if union else 1.0
    w = V["w"]; wj = sum(w.get(c, 1) for c in inter) / sum(w.get(c, 1) for c in union) if union else 1.0
    out = {"code_overlap": j, "patient_weighted_overlap": wj,
           "recall": len(inter) / len(want) if want else 1.0, "precision": len(inter) / len(got) if got else 0.0,
           "n_expanded_agent": len(got), "n_expanded_expert": len(want)}
    mode = _mode(ep)
    if mode == "codes":
        out["reward"] = 0.5 * j + 0.5 * wj; return out
    ce = _expert_cohort(key); ca = cohort(got) if got != want else ce
    ni = len(np.intersect1d(ce, ca, assume_unique=True)); nu = len(ce) + len(ca) - ni
    oj = ni / nu if nu else 1.0
    out.update(cohort_jaccard=oj, cohort_sensitivity=ni / len(ce) if len(ce) else 1.0,
               cohort_ppv=ni / len(ca) if len(ca) else 0.0, n_cohort_agent=int(len(ca)), n_cohort_expert=int(len(ce)))
    out["reward"] = 0.5 * oj + 0.25 * j + 0.25 * wj
    return out
def key_in_episode_ids(ep, key):
    """The expert expression written in this episode's (possibly obfuscated) IDs: for self-checks."""
    m = _id_map(ep["episode_id"]) if (ep.get("variant") or {}).get("obfuscate_ids") else None
    return {"items": [{**i, "concept_id": m.get(i["concept_id"], 0) if m else i["concept_id"]} for i in key["items"]]}
OUTPUT_FILE = "output/answer.json"
