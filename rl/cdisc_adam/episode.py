"""CDISC ADaM derivation episodes (CDISCPILOT01). One episode = derive one ADSL/ADAE variable, a family of related
variables, or a whole dataset, from SDTM plus the sponsor's ADaM specification. Reward = class-balanced cell
accuracy against the official pilot ADaM datasets.

Variants keep the official derivations but change the surface so recalled pilot values stop working: a random
60-90% subset of subjects, remapped subject IDs, every date shifted by a multiple of 4 years (leap-year structure,
and so every duration and relative day, is unchanged), and shuffled rows. The key is transformed identically."""
import functools, json, pathlib, random, re
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).parent
OUTPUT_FILE = "output"          # a folder: adsl.csv and/or adae.csv
DATES = {"TRTSDT", "TRTEDT", "DISONSDT", "VISIT1DT", "RFENDT", "ASTDT", "AENDT"}
EQUIV = {"BMIBLGR1": {">30": ">=30"}}
KEYS = {"ADSL": ["USUBJID"], "ADAE": ["USUBJID", "AESEQ"]}
SAS0 = pd.Timestamp("1960-01-01")
# ---------------- data ----------------
@functools.lru_cache(maxsize=1)
def _sdtm():
    return {p.name[:-7]: pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((HERE / "data/sdtm").glob("*.csv.gz"))}
@functools.lru_cache(maxsize=1)
def _official():
    return {d: pd.read_csv(HERE / f"keys/{d.lower()}.csv", dtype=str, keep_default_na=False) for d in KEYS}
# ---------------- variants ----------------
def sample_variant(base_id, seed):
    r = random.Random(f"{base_id}|{seed}")
    return {"seed": seed, "subject_fraction": round(r.uniform(0.6, 0.9), 2), "remap_ids": True,
            "year_shift": 4 * r.choice([-3, -2, -1, 1, 2, 3]), "shuffle_rows": True}
@functools.lru_cache(maxsize=256)
def _plan(episode_id, frac, shift):
    """(kept original USUBJIDs, old->new USUBJID, old->new SUBJID) for a variant."""
    dm = _sdtm()["dm"]; r = random.Random(f"plan|{episode_id}")
    subs = sorted(dm.USUBJID); keep = set(r.sample(subs, round(len(subs) * frac)))
    new = r.sample(range(1000, 10000), len(subs)); umap, smap = {}, {}
    for (u, s, site), n in zip(dm.sort_values("USUBJID")[["USUBJID", "SUBJID", "SITEID"]].itertuples(index=False), new):
        umap[u] = f"{u.split('-')[0]}-{site}-{n}"; smap[s] = str(n)
    return frozenset(keep), umap, smap
def _variant_args(ep):
    v = ep.get("variant") or {}
    return v, (_plan(ep["episode_id"], v["subject_fraction"], v["year_shift"]) if v else None)
_ISO_ANY = re.compile(r"^(\d{4})(-\d{2}(-\d{2}(T[\d:.]+)?)?)?$")
_ISO_FULLISH = re.compile(r"^(\d{4})(-\d{2}(-\d{2}(T[\d:.]+)?)?)$")
def _shift_col(s, years, dtc):
    rx = _ISO_ANY if dtc else _ISO_FULLISH
    def f(x):
        m = rx.match(x) if x else None
        return f"{int(m.group(1)) + years}{x[4:]}" if m else x
    return s.map(f)
def _transform_sdtm(ep):
    v, plan = _variant_args(ep); out = {}
    for name, d in _sdtm().items():
        d = d.copy()
        if plan:
            keep, umap, smap = plan
            if "USUBJID" in d: d = d[d.USUBJID.isin(keep)]; d["USUBJID"] = d.USUBJID.map(umap)
            if "SUBJID" in d: d["SUBJID"] = d.SUBJID.map(smap).fillna(d.SUBJID)
            for c in d.columns:
                if c in ("USUBJID", "SUBJID", "STUDYID", "DOMAIN"): continue
                d[c] = _shift_col(d[c], v["year_shift"], c.endswith("DTC"))
            if v.get("shuffle_rows"): d = d.sample(frac=1, random_state=v["seed"])
        out[name] = d
    return out
def key_for(ep):
    return _key_cached(ep["episode_id"], json.dumps(ep.get("variant"), sort_keys=True), tuple(ep["variables"]), ep["dataset"])
@functools.lru_cache(maxsize=512)
def _key_cached(episode_id, vjson, variables, dataset):
    ep = {"episode_id": episode_id, "variant": json.loads(vjson)}
    v, plan = _variant_args(ep); key = {}
    for ds in (["ADSL", "ADAE"] if dataset == "BOTH" else [dataset]):
        vars_ = [x for x in variables if x.split(".")[0] == ds]
        cols = [x.split(".")[1] for x in vars_]
        k = _official()[ds][KEYS[ds] + cols].copy()
        if plan:
            keep, umap, _ = plan; k = k[k.USUBJID.isin(keep)].copy(); k["USUBJID"] = k.USUBJID.map(umap)
            for c in cols:
                if c in DATES: k[c] = k[c].map(lambda x: str(int(float(x)) + 1461 * v["year_shift"] // 4) if x else x)
        key[ds] = k.reset_index(drop=True)
    return key
def key_in_episode_ids(ep, key):
    return {ds: k.to_dict("records") for ds, k in key.items()}
# ---------------- workspace ----------------
def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data/sdtm").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    for name, d in _transform_sdtm(ep).items(): d.to_csv(work / f"data/sdtm/{name}.csv", index=False)
    spec = pd.read_csv(HERE / "data/adam_specification.csv", dtype=str, keep_default_na=False)
    spec.to_csv(work / "data/adam_specification.csv", index=False)
    (work / "data/sap_site_pooling.md").write_text((HERE / "data/sap_site_pooling.md").read_text())
    ds = ep["dataset"]; targets = ep["variables"]
    files = {"ADSL": "`output/adsl.csv`: one row per subject that belongs in ADSL, with `USUBJID`",
             "ADAE": "`output/adae.csv`: one row per adverse event of the ADSL subjects, with `USUBJID`, `AESEQ`"}
    need = ["ADSL", "ADAE"] if ds == "BOTH" else [ds]
    out = "\n".join(f"- {files[d]} and: " + ", ".join(f"`{t.split('.')[1]}`" for t in targets if t.startswith(d)) for d in need)
    t = (HERE / "instruction_template.md").read_text().replace("{OUTPUTS}", out).replace("{N_TARGETS}", str(len(targets)))
    (work / "instruction.md").write_text(t)
    return work
# ---------------- scoring ----------------
def load_answer(path):
    path = pathlib.Path(path); ans = {}
    for ds in KEYS:
        f = path / f"{ds.lower()}.csv"
        if f.exists():
            d = pd.read_csv(f, dtype=str, keep_default_na=False); d.columns = [c.strip().upper() for c in d.columns]
            ans[ds] = d.to_dict("records")
    return ans
def _norm(v, var):
    if v is None or (isinstance(v, float) and np.isnan(v)): return ""
    s = str(v).strip()
    if s.lower() in ("nan", "none", ".", "nat"): return ""
    if var in DATES:
        try: return str(int(round(float(s))))
        except ValueError:
            try: return str((pd.Timestamp(s[:10]) - SAS0).days)
            except Exception: return s
    s = s.upper(); return EQUIV.get(var, {}).get(s.lower(), s)
def _same(a, b, var):
    if a == b: return True
    try: fa, fb = float(a), float(b); return abs(fa - fb) <= max(0.051, 0.005 * abs(fb))
    except ValueError: return False
def _keynorm(c, x):
    x = str(x).strip()
    if c == "AESEQ":
        try: return str(int(float(x)))
        except ValueError: return x
    return x
def reward(ep, answer, key):
    per = {}
    for ds, k in key.items():
        kc = KEYS[ds]; rows = (answer or {}).get(ds) or []
        o = pd.DataFrame(rows, dtype=str) if rows else pd.DataFrame(columns=kc)
        o.columns = [str(c).strip().upper() for c in o.columns]
        cols = [c for c in k.columns if c not in kc]
        if not set(kc) <= set(o.columns) or o.empty:
            per.update({f"{ds}.{c}": 0.0 for c in cols}); continue
        o = o.copy(); kk = k.copy()
        for c in kc: o[c] = o[c].map(lambda x: _keynorm(c, x)); kk[c] = kk[c].map(lambda x: _keynorm(c, x))
        o = o.drop_duplicates(kc)
        idx = o.set_index(kc).index; kidx = kk.set_index(kc).index
        extra = int((~idx.isin(kidx)).sum()); m = kk.merge(o, on=kc, how="left", suffixes=("", "_o"), indicator=True)
        penalty = len(kk) / (len(kk) + extra) if len(kk) else 0.0
        for c in cols:
            col = c + "_o" if c + "_o" in m else None
            if col is None: per[f"{ds}.{c}"] = 0.0; continue
            want = [_norm(x, c) for x in m[c]]
            ok = np.array([(r == "both") and _same(_norm(a, c), w, c) for a, w, r in zip(m[col], want, m["_merge"])])
            vals = set(want)   # class-balanced: a constant or all-empty column cannot score well
            classes = [np.array([w == x for w in want]) for x in vals] if len(vals) <= 12 else \
                      [np.array([w == "" for w in want]), np.array([w != "" for w in want])]
            classes = [cl for cl in classes if cl.any()]
            per[f"{ds}.{c}"] = float(np.mean([ok[cl].mean() for cl in classes])) * penalty
    return {"reward": float(np.mean(list(per.values()))) if per else 0.0, **per}
