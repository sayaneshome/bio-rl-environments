"""CDISC ADaM derivation episodes (CDISCPILOT01). One episode = derive one ADaM variable, a family of related
variables, or a whole dataset, from SDTM plus the sponsor's ADaM specification and SAP excerpts. Datasets: ADSL,
ADAE and the BDS datasets ADVS, ADLBC, ADLBH, ADQSADAS, ADQSCIBC, ADQSNPIX and ADTTE (visit windowing, baseline,
change from baseline, LOCF imputation, time to event). Reward = chance-corrected, class-balanced cell accuracy (a constant column scores 0) against the official
pilot ADaM datasets, with rows matched on each dataset's record key (data/datasets.json). For BDS datasets the key
includes the analysis visit (AVISITN), so windowing errors show up as missing and extra rows.

Ambiguity episodes: where the specification is blank or contradicts the delivered datasets (e.g. R2A1LO specified as
AVAL/A1HI; the time-to-event censoring rule), the workspace also holds the delivered values for ~10% of subjects
(data/examples_<dataset>.csv). Those subjects are not scored.

Executable code: the agent must also write output/derive.py, which regenerates its CSV files from data/. When an
answer is read from a workspace (Env.score(ep, work)), derive.py is run in a fresh copy of the workspace and the
reward is multiplied by 1.0 if it reproduces the submitted files (>= 99% of cells), 0.5 if it runs but differs, and
0 if it is missing or fails. Set BIO_RL_CDISC_RUN_CODE=0 to skip this step. The run is not network-sandboxed: use a
container for isolation. Answers passed as dicts (self-checks) are not run.

Variants keep the official derivations but change the surface so recalled pilot values stop working: a random
60-90% subset of subjects, remapped subject IDs, every date shifted by a multiple of 4 years (leap-year structure,
and so every duration and relative day, is unchanged), and shuffled rows. The key is transformed identically."""
import functools, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).parent
OUTPUT_FILE = "output"          # a folder: <dataset>.csv files plus derive.py
META = json.load(open(HERE / "data/datasets.json"))
KEYS = {ds: m["keys"] for ds, m in META.items()}
DATES = {"TRTSDT", "TRTEDT", "DISONSDT", "VISIT1DT", "RFENDT", "ASTDT", "AENDT", "ADT", "STARTDT"}
EQUIV = {"BMIBLGR1": {">30": ">=30"}}
SAS0 = pd.Timestamp("1960-01-01")
EXAMPLE_FRACTION = 0.10
# ---------------- data ----------------
@functools.lru_cache(maxsize=1)
def _sdtm():
    return {p.name[:-7]: pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((HERE / "data/sdtm").glob("*.csv.gz"))}
@functools.lru_cache(maxsize=None)
def _official(ds):
    return pd.read_csv(HERE / f"keys/{ds.lower()}.csv.gz", dtype=str, keep_default_na=False)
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
def _key_and_examples(ep):
    return _kx_cached(ep["episode_id"], json.dumps(ep.get("variant"), sort_keys=True), tuple(ep["variables"]), ep["dataset"], bool(ep.get("ambiguity")))
@functools.lru_cache(maxsize=512)
def _kx_cached(episode_id, vjson, variables, ds, ambiguity):
    ep = {"episode_id": episode_id, "variant": json.loads(vjson)}
    v, plan = _variant_args(ep)
    cols = [x.split(".")[1] for x in variables if x.split(".")[0] == ds]
    k = _official(ds)[KEYS[ds] + [c for c in cols if c not in KEYS[ds]]].copy()
    if plan:
        keep, umap, _ = plan; k = k[k.USUBJID.isin(keep)].copy(); k["USUBJID"] = k.USUBJID.map(umap)
        for c in k.columns:
            if c in DATES: k[c] = k[c].map(lambda x: str(int(float(x)) + 1461 * v["year_shift"] // 4) if x else x)
    k = k.reset_index(drop=True); ex = k.iloc[0:0]
    if ambiguity:
        subs = sorted(set(k.USUBJID)); r = random.Random(f"examples|{episode_id}")
        pick = set(r.sample(subs, max(3, round(len(subs) * EXAMPLE_FRACTION))))
        ex = k[k.USUBJID.isin(pick)].reset_index(drop=True); k = k[~k.USUBJID.isin(pick)].reset_index(drop=True)
    return {ds: k}, ex
def key_for(ep):
    return _key_and_examples(ep)[0]
def key_in_episode_ids(ep, key):
    return {ds: k.to_dict("records") for ds, k in key.items()}
# ---------------- workspace ----------------
def _file(ds): return f"output/{META[ds]['file']}"
def make_workspace(ep, work, key=None):
    work = pathlib.Path(work); (work / "data/sdtm").mkdir(parents=True, exist_ok=True); (work / "output").mkdir(exist_ok=True)
    for name, d in _transform_sdtm(ep).items(): d.to_csv(work / f"data/sdtm/{name}.csv", index=False)
    for f in ("adam_specification.csv", "sap_site_pooling.md", "sap_analysis_windows.md", "datasets.json"):
        shutil.copy(HERE / "data" / f, work / "data" / f)
    ds = ep["dataset"]; targets = [t.split(".")[1] for t in ep["variables"]]
    keys = ", ".join(f"`{k}`" for k in KEYS[ds])
    out = f"- `{_file(ds)}`: {META[ds]['rows']}, with the record key {keys} and: " + ", ".join(f"`{t}`" for t in targets if t not in KEYS[ds])
    notes = ""
    if ep.get("ambiguity"):
        ex = _key_and_examples(ep)[1]; f = f"data/examples_{ds.lower()}.csv"
        ex.to_csv(work / f, index=False)
        notes = (f"\n## Specification gaps\nThe specification for this dataset is incomplete or contradicts the delivered datasets for some of the target variables. "
                 f"`{f}` holds the delivered values of the target variables for {ex.USUBJID.nunique()} subjects: your derivation must reproduce them. "
                 "Those subjects are not scored; include or omit them as you like.\n")
    t = (HERE / "instruction_template.md").read_text().replace("{OUTPUTS}", out).replace("{N_TARGETS}", str(len(targets))).replace("{NOTES}", notes)
    (work / "instruction.md").write_text(t)
    return work
# ---------------- answers ----------------
def _read_outputs(folder):
    ans = {}
    for ds, m in META.items():
        f = pathlib.Path(folder) / m["file"]
        if f.exists():
            try:
                d = pd.read_csv(f, dtype=str, keep_default_na=False); d.columns = [c.strip().upper() for c in d.columns]
                ans[ds] = d.to_dict("records")
            except Exception: pass
    return ans
def _same_frames(a, b):
    """Share of cells (over a's columns and rows) that b reproduces, after sorting both by all of a's columns."""
    a, b = pd.DataFrame(a, dtype=str), pd.DataFrame(b, dtype=str)
    if a.empty: return 1.0 if b.empty else 0.0
    if not set(a.columns) <= set(b.columns) or len(a) != len(b): return 0.0
    cols = list(a.columns); a = a.sort_values(cols).reset_index(drop=True); b = b[cols].sort_values(cols).reset_index(drop=True)
    return float((a.fillna("").values == b.fillna("").values).mean())
def _run_code(work, submitted):
    script = work / "output/derive.py"
    if not script.exists(): return {"present": False, "ran": False, "reproduces": 0.0}
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="cdisc_rerun_"))
    try:
        shutil.copytree(work / "data", tmp / "data"); (tmp / "output").mkdir(); shutil.copy(script, tmp / "output/derive.py")
        p = subprocess.run([sys.executable, "output/derive.py"], cwd=tmp, capture_output=True, text=True, timeout=600)
        if p.returncode != 0: return {"present": True, "ran": False, "reproduces": 0.0, "stderr": p.stderr[-300:]}
        regen = _read_outputs(tmp / "output")
        rep = min([_same_frames(rows, regen.get(ds, [])) for ds, rows in submitted.items()] or [0.0])
        return {"present": True, "ran": True, "reproduces": rep}
    except subprocess.TimeoutExpired: return {"present": True, "ran": False, "reproduces": 0.0, "stderr": "timeout"}
    finally: shutil.rmtree(tmp, ignore_errors=True)
def load_answer(path):
    path = pathlib.Path(path); ans = _read_outputs(path)
    if os.environ.get("BIO_RL_CDISC_RUN_CODE", "1") != "0": ans["_code"] = _run_code(path.parent, {k: v for k, v in ans.items()})
    return ans
# ---------------- scoring ----------------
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
    x = "" if x is None else str(x).strip()
    if x.lower() in ("", "nan", "none", "."): return ""
    if c == "USUBJID": return x
    try:
        f = float(x); f = 0.0 if abs(f) < 1e-10 else f
        return str(int(f)) if f.is_integer() else repr(round(f, 6))
    except ValueError: return x.upper()
def reward(ep, answer, key):
    per = {}
    for ds, k in key.items():
        kc = KEYS[ds]; rows = (answer or {}).get(ds) or []
        o = pd.DataFrame(rows, dtype=str) if rows else pd.DataFrame(columns=kc)
        o.columns = [str(c).strip().upper() for c in o.columns]
        cols = [c for c in k.columns if c not in kc]
        if not set(kc) <= set(o.columns) or o.empty:
            per.update({f"{ds}.{c}": 0.0 for c in cols} or {f"{ds}.rows": 0.0}); continue
        o = o.copy(); kk = k.copy()
        for c in kc: o[c] = o[c].map(lambda x: _keynorm(c, x)); kk[c] = kk[c].map(lambda x: _keynorm(c, x))
        o = o.drop_duplicates(kc)
        if ep.get("ambiguity"):
            ex_subj = set(_key_and_examples(ep)[1].USUBJID); o = o[~o.USUBJID.isin(ex_subj)]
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
            bal = float(np.mean([ok[cl].mean() for cl in classes])); kcls = len(classes)
            if kcls > 1: bal = max(0.0, (bal - 1 / kcls) / (1 - 1 / kcls))   # chance-corrected: a constant column scores 0
            per[f"{ds}.{c}"] = bal * penalty
        if not cols:   # key-only target (e.g. AVISITN in a BDS key): score row recovery
            per[f"{ds}.rows"] = float(m["_merge"].eq("both").mean() if len(m) else 0.0) * penalty
    r = float(np.mean([v for v in per.values()])) if per else 0.0
    code = (answer or {}).get("_code")
    if code is not None:
        f = 1.0 if code.get("ran") and code.get("reproduces", 0) >= 0.99 else (0.5 if code.get("ran") else 0.0)
        r *= f; per["code_factor"] = f; per.update({f"code_{k}": v for k, v in code.items() if k != "stderr"})
    return {"reward": r, **per}
