import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Build rl/cdisc_adam (v2, hardened) from the CDISC pilot (CDISCPILOT01) in phuse-scripts.

  git clone https://github.com/phuse-org/phuse-scripts $BIO_RL_RAW/phuse-scripts
  BIO_RL_RAW=... python rl/builders/build_cdisc_rl.py [path to ADSL/ADAE adam_specification.csv]

v2 adds the BDS datasets (ADVS, ADLBC, ADLBH, ADQSADAS, ADQSCIBC, ADQSNPIX, ADTTE): visit windowing, baseline and
change from baseline, record selection (ANL01FL), LOCF imputation and time to event. Their specification is parsed
from the pilot's ADaM define.xml (blank and wrong derivations kept, as delivered). Ambiguity episodes, where the
specification is blank or contradicts the delivered data, ship the delivered values for ~10% of subjects as examples.
phuse-scripts holds no second independent study with official ADaM (updated_cdiscpilot, TDF_* and cdisc-split are
revisions or splits of CDISCPILOT01).

Writes data/ (SDTM as csv.gz, spec, SAP excerpts, datasets.json), keys/ (official ADaM, private) and episodes/."""
import sys, json, importlib.util, xml.etree.ElementTree as ET
import numpy as np, pandas as pd
E = RL / "cdisc_adam"; P = f"{RAW}/phuse-scripts/data"
SPEC = sys.argv[1] if len(sys.argv) > 1 else str(RL.parent / "cdisc/environments/cdisc-adam-derivation/environment/data/adam_specification.csv")
rd = lambda f: pd.read_sas(f, encoding="latin1")
DOMAINS = ["dm", "suppdm", "ex", "ae", "suppae", "ds", "suppds", "sv", "vs", "lb", "qs", "mh", "sc", "cm", "ta", "te", "tv", "ti", "ts", "se"]
def clean(d):
    d = d.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            x = d[c].where(d[c].isna() | (d[c].abs() >= 1e-10), 0.0)      # SAS transport stores 0 as 5e-79; keep missing as missing
            d[c] = x.map(lambda v: "" if pd.isna(v) else (str(int(v)) if float(v).is_integer() else repr(round(float(v), 6))))
        else: d[c] = d[c].fillna("").astype(str)
    return d
for sub in ("data/sdtm", "keys", "episodes"): (E / sub).mkdir(parents=True, exist_ok=True)
for f in (E / "keys").glob("*.csv"): f.unlink()          # v1 key files
for d in DOMAINS: clean(rd(f"{P}/sdtm/cdiscpilot01/{d}.xpt")).to_csv(E / f"data/sdtm/{d}.csv.gz", index=False, compression="gzip")
# ---------------- datasets, record keys, official data ----------------
META = {
    "ADSL": {"keys": ["USUBJID"], "file": "adsl.csv", "rows": "one row per subject that belongs in ADSL"},
    "ADAE": {"keys": ["USUBJID", "AESEQ"], "file": "adae.csv", "rows": "one row per adverse event of the ADSL subjects"},
    "ADVS": {"keys": ["USUBJID", "PARAMCD", "AVISITN", "VSSEQ"], "file": "advs.csv", "rows": "one row per vital-signs analysis record (AVISITN empty where the record is not in a per-visit analysis)"},
    "ADLBC": {"keys": ["USUBJID", "PARAMCD", "VISITNUM", "AVISITN"], "file": "adlbc.csv", "rows": "one row per chemistry analysis record"},
    "ADLBH": {"keys": ["USUBJID", "PARAMCD", "VISITNUM", "AVISITN"], "file": "adlbh.csv", "rows": "one row per hematology analysis record"},
    "ADQSADAS": {"keys": ["USUBJID", "PARAMCD", "VISITNUM", "AVISITN"], "file": "adqsadas.csv", "rows": "one row per ADAS-Cog analysis record, including imputed records (VISITNUM of the source record)"},
    "ADQSCIBC": {"keys": ["USUBJID", "VISITNUM", "AVISITN"], "file": "adqscibc.csv", "rows": "one row per CIBIC+ analysis record, including imputed records (VISITNUM of the source record)"},
    "ADQSNPIX": {"keys": ["USUBJID", "PARAMCD", "VISITNUM"], "file": "adqsnpix.csv", "rows": "one row per NPI-X analysis record, including derived summary records (VISITNUM empty where there is no single source visit)"},
    "ADTTE": {"keys": ["USUBJID"], "file": "adtte.csv", "rows": "one row per subject in the time-to-event analysis"},
}
json.dump(META, open(E / "data/datasets.json", "w"), indent=1)
FAM = {   # family -> (dataset, variables)
    "adsl_trt": ("ADSL", ["TRT01P", "TRT01PN", "TRT01A", "TRT01AN"]), "adsl_exposure": ("ADSL", ["TRTSDT", "TRTEDT", "TRTDUR", "CUMDOSE", "AVGDD"]),
    "adsl_demog": ("ADSL", ["SITEGR1", "AGEGR1", "AGEGR1N", "RACEN", "EDUCLVL", "MMSETOT"]), "adsl_pop": ("ADSL", ["SAFFL", "ITTFL", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL"]),
    "adsl_baseline": ("ADSL", ["HEIGHTBL", "WEIGHTBL", "BMIBL", "BMIBLGR1"]), "adsl_disease": ("ADSL", ["DISONSDT", "VISIT1DT", "DURDIS", "DURDSGR1"]),
    "adsl_dispo": ("ADSL", ["VISNUMEN", "RFENDT", "DCDECOD", "DCREASCD", "DISCONFL", "DSRAEFL"]),
    "adae_trt": ("ADAE", ["TRTA", "TRTAN"]), "adae_dates": ("ADAE", ["ASTDT", "ASTDTF", "ASTDY", "AENDT", "AENDY", "ADURN", "ADURU", "TRTEMFL"]),
    "adae_occ": ("ADAE", ["AOCCFL", "AOCCSFL", "AOCCPFL", "AOCC02FL", "AOCC03FL", "AOCC04FL"]), "adae_cq": ("ADAE", ["CQ01NAM", "AOCC01FL"]),
    "advs_change": ("ADVS", ["AVAL", "BASE", "CHG", "PCHG", "ABLFL"]), "advs_visit": ("ADVS", ["AVISIT", "ANL01FL", "ADY"]),
    "adlbc_change": ("ADLBC", ["AVISIT", "AVAL", "BASE", "CHG", "ABLFL"]), "adlbc_range": ("ADLBC", ["ANRIND", "BNRIND", "R2A1LO", "R2A1HI", "ALBTRVAL"]),
    "adlbc_flags": ("ADLBC", ["ANL01FL", "AENTMTFL"]),
    "adlbh_change": ("ADLBH", ["AVISIT", "AVAL", "BASE", "CHG", "ABLFL"]), "adlbh_range": ("ADLBH", ["ANRIND", "BNRIND", "R2A1LO", "R2A1HI", "ALBTRVAL"]),
    "adlbh_flags": ("ADLBH", ["ANL01FL", "AENTMTFL"]),
    "adas_window": ("ADQSADAS", ["AVISIT", "AWTDIFF", "ANL01FL", "DTYPE"]), "adas_change": ("ADQSADAS", ["AVAL", "BASE", "CHG", "PCHG", "ABLFL"]),
    "cibc": ("ADQSCIBC", ["AVISIT", "AVAL", "ANL01FL", "DTYPE"]),
    "npix_window": ("ADQSNPIX", ["AVISIT", "AVISITN", "ANL01FL", "DTYPE", "PARAMTYP"]), "npix_change": ("ADQSNPIX", ["AVAL", "BASE", "CHG", "ABLFL"]),
    "tte": ("ADTTE", ["AVAL", "STARTDT", "ADT", "CNSR", "EVNTDESC", "SRCDOM", "SRCVAR", "SRCSEQ"]),
}
AMBIG = {"adlbc_range", "adlbh_range", "npix_window", "npix_change", "tte"}   # spec blank or contradicted by the delivered data
TEST_FAM = {"adsl_exposure", "adsl_disease", "adae_occ", "adas_window", "adas_change", "cibc", "tte"}
SINGLES = {"ADVS": ["BASE", "ANL01FL"], "ADLBC": ["ANRIND", "AENTMTFL", "R2A1LO"], "ADLBH": ["BASE"], "ADQSADAS": ["AVAL", "ANL01FL", "DTYPE"],
           "ADQSCIBC": ["AVAL", "DTYPE"], "ADQSNPIX": ["AVAL"], "ADTTE": ["CNSR", "ADT"]}
official = {ds: clean(rd(f"{P}/adam/cdiscpilot01/{ds.lower()}.xpt")) for ds in META}
for ds, m in META.items():
    cols = list(dict.fromkeys(m["keys"] + [v for f, (d, vs) in FAM.items() if d == ds for v in vs]))
    k = official[ds][cols]; assert not k.duplicated(m["keys"]).any(), f"{ds}: record key not unique"
    k.to_csv(E / f"keys/{ds.lower()}.csv.gz", index=False, compression="gzip")
json.dump({"families": {f: [d, vs] for f, (d, vs) in FAM.items()}, "test_families": sorted(TEST_FAM), "ambiguity": sorted(AMBIG)}, open(E / "keys/targets.json", "w"), indent=1)
# ---------------- specification: ADSL/ADAE (flattened define) + BDS parsed from define.xml ----------------
spec = pd.read_csv(SPEC).drop(columns=["scored"], errors="ignore"); spec["parameter"] = ""
root = ET.parse(f"{P}/adam/cdiscpilot01/define.xml").getroot(); L = lambda e: e.tag.split("}")[1]
items, groups, vlists, codes = {}, {}, {}, {}
for e in root.iter():
    t = L(e)
    if t == "ItemDef": items[e.get("OID")] = e
    elif t == "ItemGroupDef": groups[e.get("OID")] = [c.get("ItemOID") for c in e if L(c) == "ItemRef"]
    elif t == "ValueListDef": vlists[e.get("OID")] = [c.get("ItemOID") for c in e if L(c) == "ItemRef"]
    elif t == "CodeList":
        vals = []
        for c in e:
            if L(c) in ("CodeListItem", "EnumeratedItem"):
                dec = "".join(x.text or "" for x in c.iter() if L(x) == "TranslatedText").strip()
                vals.append(f"{c.get('CodedValue')}" + (f"={dec}" if dec and dec != c.get("CodedValue") else ""))
        codes[e.get("OID")] = "; ".join(vals)
lab = lambda e: next((v for k, v in e.attrib.items() if k.endswith("Label")), "")
def row(ds, e, param=""):
    cl = next((c.get("CodeListOID") for c in e if L(c) == "CodeListRef"), None)
    return {"dataset": ds, "variable": e.get("Name"), "label": lab(e), "type": e.get("DataType"), "origin": e.get("Origin") or "",
            "derivation": (e.get("Comment") or "").strip(), "allowed_values": codes.get(cl, "") if cl else "", "parameter": param}
rows = []
for ds in [d for d in META if d not in ("ADSL", "ADAE")]:
    for oid in groups[ds]:
        e = items[oid]; rows.append(row(ds, e))
        for vl in [c.get("ValueListOID") for c in e if L(c) == "ValueListRef"]:
            for vo in vlists.get(vl, []):
                if vo in items: rows.append(row(ds, items[vo], param=vo.split(".")[-1]))
spec = pd.concat([spec, pd.DataFrame(rows)], ignore_index=True)
spec.to_csv(E / "data/adam_specification.csv", index=False)
print("spec rows", spec.groupby("dataset").size().to_dict())
# ---------------- SAP excerpts ----------------
dm = official["ADSL"]; sdm = clean(rd(f"{P}/sdtm/cdiscpilot01/dm.xpt")); r = sdm[sdm.ARM != "Screen Failure"]
ct = pd.crosstab(r.SITEID, r.ARM)
(E / "data/sap_site_pooling.md").write_text(
    "# SAP section 7.1 (excerpt): pooling of investigative sites\n\n"
    "Sites that randomized fewer than 3 subjects in any one treatment group are pooled into a single pseudo-site, "
    "coded 900. Pooling was decided once, on the full randomized population at database lock, using the counts below; "
    "it does not change if an analysis uses a subset of subjects.\n\n"
    "| Site | " + " | ".join(ct.columns) + " |\n|---|" + "---|" * len(ct.columns) + "\n" +
    "\n".join(f"| {s} | " + " | ".join(str(int(x)) for x in row_) + " |" for s, row_ in ct.iterrows()) + "\n")
pooled = {s for s, row_ in ct.iterrows() if row_.min() < 3}
chk = official["ADSL"][["USUBJID", "SITEGR1"]].merge(sdm[["USUBJID", "SITEID"]], on="USUBJID"); assert all((chk.SITEGR1 == "900") == chk.SITEID.isin(pooled)), "pooling rule mismatch"
def windows(ds):
    w = official[ds][["AVISIT", "AVISITN", "AWLO", "AWHI", "AWTARGET"]].drop_duplicates().copy(); w["n"] = pd.to_numeric(w.AVISITN); w = w.sort_values("n")
    rng = lambda a, b: f"<= {b}" if a == "" else (f">= {a}" if b == "" else f"{a} to {b}")
    return "| Analysis visit | AVISITN | Study days | Target day |\n|---|---|---|---|\n" + "\n".join(f"| {x.AVISIT.strip()} | {x.AVISITN} | {rng(x.AWLO, x.AWHI)} | {x.AWTARGET} |" for x in w.itertuples()) + "\n"
(E / "data/sap_analysis_windows.md").write_text(
    "# SAP section 8.2 (paraphrased excerpt): analysis windows, record selection and imputation\n\n"
    "Study day = assessment date - date of first dose + 1 for assessments on or after the first dose (there is no day 0).\n\n"
    "## ADAS-Cog (11) and CIBIC+\nAssessments are assigned to analysis visits by study day (CIBIC+ has no baseline assessment):\n\n" + windows("ADQSADAS") +
    "\nIf more than one assessment falls in a window, the one closest to the target day is used for analysis (ANL01FL = 'Y'). "
    "Missing Week 8, 16 and 24 values of the ADAS-Cog (11) total score and of the CIBIC+ score are imputed by last observation carried forward "
    "(DTYPE = 'LOCF'). Individual ADAS-Cog items are not imputed.\n\n"
    "## NPI-X\nAssessments are assigned to two-weekly analysis windows:\n\n" + windows("ADQSNPIX") +
    "\nThe NPI-X summary parameter is the mean of the total score over the Week 4 to Week 24 windows (AVISIT 'Weeks 4-24').\n")
# ---------------- episodes ----------------
eps = []
add = lambda eid, ds, vs, fam, **kw: eps.append({"episode_id": eid, "dataset": ds, "variables": [f"{ds}.{v}" for v in vs], "family": fam,
                                                  "split": "test" if fam in TEST_FAM else "train", "ambiguity": fam in AMBIG, **kw})
fam_of = {(d, v): f for f, (d, vs) in FAM.items() for v in vs}
for f, (ds, vs) in FAM.items():
    if ds in ("ADSL", "ADAE"):
        for v in vs: add(f"cdisc-{ds}-{v}", ds, [v], f)
    add(f"cdisc-{ds}-family-{f}", ds, vs, f)
for ds, vs in SINGLES.items():
    for v in vs: add(f"cdisc-{ds}-{v}", ds, [v], fam_of[(ds, v)])
for ds in META:
    vs = list(dict.fromkeys(v for f, (d, x) in FAM.items() if d == ds for v in x)); fams = {f for f, (d, _) in FAM.items() if d == ds}
    split_fam = next(iter(fams & TEST_FAM), None) or sorted(fams)[0]
    eps.append({"episode_id": f"cdisc-{ds}-all", "dataset": ds, "variables": [f"{ds}.{v}" for v in vs], "family": "all",
                "split": "test" if (fams & TEST_FAM) or ds in ("ADSL", "ADAE") else "train", "ambiguity": bool(fams & AMBIG)})
# hardest: time to event with no examples (the label and PARAM must override the stated censoring rule)
eps.append({"episode_id": "cdisc-ADTTE-noexamples", "dataset": "ADTTE", "variables": [f"ADTTE.{v}" for v in FAM["tte"][1]], "family": "tte", "split": "test", "ambiguity": False})
assert len({e["episode_id"] for e in eps}) == len(eps)
# ---------------- naive baseline: copy the obvious SDTM column; every record a per-visit analysis record ----------------
spec_m = importlib.util.spec_from_file_location("cd", E / "episode.py"); M = importlib.util.module_from_spec(spec_m); spec_m.loader.exec_module(M)
S = M._sdtm(); d = S["dm"][S["dm"].ARM != "Screen Failure"].copy(); ae = S["ae"]
d["TRT01P"] = d.ARM; d["TRT01A"] = d.ARM; d["SITEGR1"] = d.SITEID
d["TRTSDT"] = d.RFXSTDTC.str[:10]; d["TRTEDT"] = d.RFXENDTC.str[:10]; d["RFENDT"] = d.RFENDTC.str[:10]
age = pd.to_numeric(d.AGE); d["AGEGR1"] = np.where(age < 65, "<65", np.where(age <= 80, "65-80", ">80")); d["AGEGR1N"] = np.where(age < 65, 1, np.where(age <= 80, 2, 3))
for f in ["SAFFL", "ITTFL", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL"]: d[f] = "Y"
a = ae[ae.USUBJID.isin(d.USUBJID)].merge(d[["USUBJID", "ARM"]], on="USUBJID"); a["TRTA"] = a.ARM
a["ASTDT"] = a.AESTDTC.str[:10]; a["AENDT"] = a.AEENDTC.str[:10]; a["TRTEMFL"] = "Y"
def bds(dom, pre, testcol, filt=None):
    x = S[dom].copy()
    if filt is not None: x = x[filt(x)]
    x = x[x.USUBJID.isin(d.USUBJID)]
    x["PARAMCD"] = x[testcol]; x["AVAL"] = x[f"{pre}STRESN"]; x["AVISITN"] = x.VISITNUM; x["AVISIT"] = x.VISIT; x["ABLFL"] = x.get(f"{pre}BLFL", "")
    b = x[x.ABLFL == "Y"].drop_duplicates(["USUBJID", "PARAMCD"]).set_index(["USUBJID", "PARAMCD"]).AVAL
    x["BASE"] = [b.get((u, p), "") for u, p in zip(x.USUBJID, x.PARAMCD)]
    num = lambda s: pd.to_numeric(s, errors="coerce")
    x["CHG"] = (num(x.AVAL) - num(x.BASE)).map(lambda v: "" if pd.isna(v) else repr(v)); x["PCHG"] = (100 * num(x.CHG) / num(x.BASE)).map(lambda v: "" if pd.isna(v) or np.isinf(v) else repr(v))
    x["ANL01FL"] = "Y"; x["DTYPE"] = ""; x["ADY"] = x.get(f"{pre}DY", ""); x["ANRIND"] = x.get(f"{pre}NRIND", ""); x["BNRIND"] = ""
    x["VSSEQ"] = x.get("VSSEQ", ""); x["AVISITN"] = x.AVISITN
    return x.to_dict("records")
qs = lambda cat: (lambda x: x.QSCAT.str.contains(cat, case=False, na=False))
naive = {"ADSL": d.to_dict("records"), "ADAE": a.to_dict("records"), "ADVS": bds("vs", "VS", "VSTESTCD"),
         "ADLBC": bds("lb", "LB", "LBTESTCD", lambda x: x.LBCAT == "CHEMISTRY"), "ADLBH": bds("lb", "LB", "LBTESTCD", lambda x: x.LBCAT == "HEMATOLOGY"),
         "ADQSADAS": bds("qs", "QS", "QSTESTCD", qs("ADAS")), "ADQSCIBC": bds("qs", "QS", "QSTESTCD", qs("CIBIC")), "ADQSNPIX": bds("qs", "QS", "QSTESTCD", qs("NPI")),
         "ADTTE": [{"USUBJID": u, "CNSR": "0", "STARTDT": s[:10], "ADT": e[:10], "SRCDOM": "ADSL", "SRCVAR": "RFENDT"} for u, s, e in zip(d.USUBJID, d.RFSTDTC, d.RFENDTC)]}
EASY = {"TRT01P", "TRT01PN", "TRT01A", "TRT01AN", "TRTA", "TRTAN", "AGEGR1", "AGEGR1N", "RACEN", "ITTFL", "EDUCLVL", "HEIGHTBL", "WEIGHTBL", "VISIT1DT", "RFENDT", "ADURU", "DCDECOD", "TRTSDT"}
HARD = {"CUMDOSE", "AVGDD", "TRTEDT", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL", "MMSETOT", "DURDIS", "VISNUMEN", "DCREASCD", "SITEGR1",
        "AOCCFL", "AOCCSFL", "AOCCPFL", "AOCC02FL", "AOCC03FL", "AOCC04FL", "CQ01NAM", "AOCC01FL", "ASTDTF", "ASTDT",
        "ANL01FL", "DTYPE", "AWTDIFF", "AENTMTFL", "R2A1LO", "CNSR", "ADT", "EVNTDESC", "SRCSEQ", "PARAMTYP"}
BDS = set(META) - {"ADSL", "ADAE"}
for ep in eps:
    ep["baseline_reward"] = round(M.reward(ep, naive, M.key_for(ep))["reward"], 4)
    vs = {x.split(".")[1] for x in ep["variables"]}
    if ep["dataset"] in BDS: ep["difficulty"] = "hard" if (len(vs) > 1 or vs & HARD or ep["ambiguity"] or ep["dataset"] in ("ADQSADAS", "ADQSCIBC", "ADQSNPIX", "ADTTE")) else "medium"
    elif len(vs) > 1: ep["difficulty"] = "hard" if vs & HARD else "medium"
    elif vs <= EASY or ep["baseline_reward"] >= 0.6: ep["difficulty"] = "easy"
    else: ep["difficulty"] = "hard" if vs & HARD else "medium"
for split in ("train", "test"):
    with open(E / f"episodes/{split}.jsonl", "w") as fh:
        for ep in eps:
            if ep["split"] == split: fh.write(json.dumps(ep) + "\n")
df = pd.DataFrame(eps); df["bds"] = df.dataset.isin(BDS)
print(df.groupby(["split", "difficulty"]).size().to_dict()); print("episodes", df.split.value_counts().to_dict(), "| BDS", int(df.bds.sum()), "| ambiguity", int(df.ambiguity.sum()))
print("baseline mean", df.baseline_reward.mean().round(3), df.groupby("split").baseline_reward.mean().round(3).to_dict(), "| BDS", df[df.bds].baseline_reward.mean().round(3))
