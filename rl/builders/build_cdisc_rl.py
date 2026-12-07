import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Build rl/cdisc_adam from the CDISC pilot (CDISCPILOT01) in phuse-scripts.

  git clone https://github.com/phuse-org/phuse-scripts $BIO_RL_RAW/phuse-scripts
  BIO_RL_RAW=... python rl/builders/build_cdisc_rl.py <path to adam_specification.csv>

The ADaM specification is the sponsor define.xml for ADSL/ADAE flattened to CSV (shipped in
cdisc/environments/cdisc-adam-derivation/environment/data/adam_specification.csv).
Writes data/ (SDTM as csv.gz, spec, SAP pooling excerpt), keys/ (official ADSL/ADAE, private) and episodes/."""
import sys, json, importlib.util, tempfile
import numpy as np, pandas as pd
E = RL / "cdisc_adam"; P = f"{RAW}/phuse-scripts/data"
SPEC = sys.argv[1] if len(sys.argv) > 1 else str(RL.parent / "cdisc/environments/cdisc-adam-derivation/environment/data/adam_specification.csv")
rd = lambda f: pd.read_sas(f, encoding="latin1")
DOMAINS = ["dm", "suppdm", "ex", "ae", "suppae", "ds", "suppds", "sv", "vs", "qs", "mh", "sc", "cm", "ta", "te", "tv", "ti", "ts", "se"]
def clean(d):
    d = d.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            x = d[c].where(d[c].abs() >= 1e-10, 0.0)      # SAS transport stores 0 as 5e-79
            d[c] = x.map(lambda v: "" if pd.isna(v) else (str(int(v)) if float(v).is_integer() else repr(round(float(v), 6))))
        else: d[c] = d[c].fillna("").astype(str)
    return d
(E / "data/sdtm").mkdir(parents=True, exist_ok=True); (E / "keys").mkdir(exist_ok=True); (E / "episodes").mkdir(exist_ok=True)
for d in DOMAINS: clean(rd(f"{P}/sdtm/cdiscpilot01/{d}.xpt")).to_csv(E / f"data/sdtm/{d}.csv.gz", index=False, compression="gzip")
spec = pd.read_csv(SPEC); spec.drop(columns=["scored"], errors="ignore").to_csv(E / "data/adam_specification.csv", index=False)
FAM = {"adsl_trt": ["TRT01P", "TRT01PN", "TRT01A", "TRT01AN"], "adsl_exposure": ["TRTSDT", "TRTEDT", "TRTDUR", "CUMDOSE", "AVGDD"],
       "adsl_demog": ["SITEGR1", "AGEGR1", "AGEGR1N", "RACEN", "EDUCLVL", "MMSETOT"], "adsl_pop": ["SAFFL", "ITTFL", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL"],
       "adsl_baseline": ["HEIGHTBL", "WEIGHTBL", "BMIBL", "BMIBLGR1"], "adsl_disease": ["DISONSDT", "VISIT1DT", "DURDIS", "DURDSGR1"],
       "adsl_dispo": ["VISNUMEN", "RFENDT", "DCDECOD", "DCREASCD", "DISCONFL", "DSRAEFL"],
       "adae_trt": ["TRTA", "TRTAN"], "adae_dates": ["ASTDT", "ASTDTF", "ASTDY", "AENDT", "AENDY", "ADURN", "ADURU", "TRTEMFL"],
       "adae_occ": ["AOCCFL", "AOCCSFL", "AOCCPFL", "AOCC02FL", "AOCC03FL", "AOCC04FL"], "adae_cq": ["CQ01NAM", "AOCC01FL"]}
TEST_FAM = {"adsl_exposure", "adsl_disease", "adae_occ"}     # 15 of 53 variables (28%); families keep related variables together
adsl = clean(rd(f"{P}/adam/cdiscpilot01/adsl.xpt")); adae = clean(rd(f"{P}/adam/cdiscpilot01/adae.xpt"))
AS = [v for f, vs in FAM.items() if f.startswith("adsl") for v in vs]; AE = [v for f, vs in FAM.items() if f.startswith("adae") for v in vs]
assert len(AS) == 35 and len(AE) == 18
adsl[["USUBJID"] + AS].to_csv(E / "keys/adsl.csv", index=False); adae[["USUBJID", "AESEQ"] + AE].to_csv(E / "keys/adae.csv", index=False)
json.dump({"ADSL": AS, "ADAE": AE, "families": FAM, "test_families": sorted(TEST_FAM)}, open(E / "keys/targets.json", "w"), indent=1)
# SAP site-pooling excerpt (rule verified against the official SITEGR1)
dm = clean(rd(f"{P}/sdtm/cdiscpilot01/dm.xpt")); r = dm[dm.ARM != "Screen Failure"]
ct = pd.crosstab(r.SITEID, r.ARM)
(E / "data/sap_site_pooling.md").write_text(
    "# SAP section 7.1 (excerpt): pooling of investigative sites\n\n"
    "Sites that randomized fewer than 3 subjects in any one treatment group are pooled into a single pseudo-site, "
    "coded 900. Pooling was decided once, on the full randomized population at database lock, using the counts below; "
    "it does not change if an analysis uses a subset of subjects.\n\n"
    "| Site | " + " | ".join(ct.columns) + " |\n|---|" + "---|" * len(ct.columns) + "\n" +
    "\n".join(f"| {s} | " + " | ".join(str(int(x)) for x in row) + " |" for s, row in ct.iterrows()) + "\n")
pooled = {s for s, row in ct.iterrows() if row.min() < 3}
chk = adsl[["USUBJID", "SITEGR1"]].merge(dm[["USUBJID", "SITEID"]], on="USUBJID"); assert all((chk.SITEGR1 == "900") == chk.SITEID.isin(pooled)), "pooling rule mismatch"
# episodes
fam_of = {v: f for f, vs in FAM.items() for v in vs}
eps = []
for v in AS + AE:
    ds = "ADSL" if v in AS else "ADAE"; f = fam_of[v]
    eps.append({"episode_id": f"cdisc-{ds}-{v}", "dataset": ds, "variables": [f"{ds}.{v}"], "family": f, "split": "test" if f in TEST_FAM else "train"})
for f, vs in FAM.items():
    ds = "ADSL" if f.startswith("adsl") else "ADAE"
    eps.append({"episode_id": f"cdisc-{ds}-family-{f}", "dataset": ds, "variables": [f"{ds}.{v}" for v in vs], "family": f, "split": "test" if f in TEST_FAM else "train"})
eps.append({"episode_id": "cdisc-ADSL-all", "dataset": "ADSL", "variables": [f"ADSL.{v}" for v in AS], "family": "all", "split": "test"})
eps.append({"episode_id": "cdisc-ADAE-all", "dataset": "ADAE", "variables": [f"ADAE.{v}" for v in AE], "family": "all", "split": "test"})
# naive baseline: copy the obvious SDTM column, all flags Y (after ~/Desktop/new_envs_build/cdisc_naive.py)
spec_m = importlib.util.spec_from_file_location("cd", E / "episode.py"); M = importlib.util.module_from_spec(spec_m); spec_m.loader.exec_module(M)
S = M._sdtm(); d = S["dm"][S["dm"].ARM != "Screen Failure"].copy(); ae = S["ae"]
d["TRT01P"] = d.ARM; d["TRT01A"] = d.ARM; d["SITEGR1"] = d.SITEID
d["TRTSDT"] = d.RFXSTDTC.str[:10]; d["TRTEDT"] = d.RFXENDTC.str[:10]; d["RFENDT"] = d.RFENDTC.str[:10]
age = pd.to_numeric(d.AGE); d["AGEGR1"] = np.where(age < 65, "<65", np.where(age <= 80, "65-80", ">80")); d["AGEGR1N"] = np.where(age < 65, 1, np.where(age <= 80, 2, 3))
for f in ["SAFFL", "ITTFL", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL"]: d[f] = "Y"
a = ae[ae.USUBJID.isin(d.USUBJID)].merge(d[["USUBJID", "ARM"]], on="USUBJID"); a["TRTA"] = a.ARM
a["ASTDT"] = a.AESTDTC.str[:10]; a["AENDT"] = a.AEENDTC.str[:10]; a["TRTEMFL"] = "Y"
naive = {"ADSL": d.to_dict("records"), "ADAE": a.to_dict("records")}
EASY = {"TRT01P", "TRT01PN", "TRT01A", "TRT01AN", "TRTA", "TRTAN", "AGEGR1", "AGEGR1N", "RACEN", "ITTFL", "EDUCLVL", "HEIGHTBL", "WEIGHTBL", "VISIT1DT", "RFENDT", "ADURU", "DCDECOD", "TRTSDT"}
HARD = {"CUMDOSE", "AVGDD", "TRTEDT", "EFFFL", "COMP8FL", "COMP16FL", "COMP24FL", "MMSETOT", "DURDIS", "VISNUMEN", "DCREASCD", "SITEGR1",
        "AOCCFL", "AOCCSFL", "AOCCPFL", "AOCC02FL", "AOCC03FL", "AOCC04FL", "CQ01NAM", "AOCC01FL", "ASTDTF", "ASTDT"}
for ep in eps:
    ep["baseline_reward"] = round(M.reward(ep, naive, M.key_for(ep))["reward"], 4)
    vs = {x.split(".")[1] for x in ep["variables"]}
    if len(vs) > 1: ep["difficulty"] = "hard" if vs & HARD else "medium"
    elif vs <= EASY or ep["baseline_reward"] >= 0.6: ep["difficulty"] = "easy"
    else: ep["difficulty"] = "hard" if vs & HARD else "medium"
for split in ("train", "test"):
    with open(E / f"episodes/{split}.jsonl", "w") as fh:
        for ep in eps:
            if ep["split"] == split: fh.write(json.dumps(ep) + "\n")
df = pd.DataFrame(eps); print(df.groupby(["split", "difficulty"]).size()); print("baseline mean", df.baseline_reward.mean().round(3), df.groupby("split").baseline_reward.mean().round(3).to_dict())
