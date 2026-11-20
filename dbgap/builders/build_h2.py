"""v2: 8 cohorts, all baseline/prior concepts, sub-cohort units merged per cohort, role-based grader."""
import json,glob,os,shutil,collections,pandas as pd
from parse import parse_dir
H=os.environ.get("TOPMED_DOCS","data_raw/topmed-dcc-harmonized-phenotypes/harmonized-variable-documentation")
DD=os.environ.get("DBGAP_DD","data_raw/dd"); OUT=os.environ.get("OUT_DIR","build/dbgap-harmonization-hard")
PHS={"ARIC":"phs000280","CARDIA":"phs000285","CHS":"phs000287","JHS":"phs000286","MESA":"phs000209","FHS":"phs000007","WHI":"phs000200","HCHS_SOL":"phs000810"}
DROP=("_incident_","followup_start_age","chd_death","vte_case_status","subcohort_1","geographic_site_1","annotated_sex_1")
if os.path.exists(OUT): shutil.rmtree(OUT)
for x in ("environment/data/catalogs","tests/hidden","solution"): os.makedirs(f"{OUT}/{x}")
units=collections.defaultdict(set); defs={}
for f in sorted(glob.glob(f"{H}/*/*.json")):
    d=json.load(open(f))
    if any(x in d["name"] for x in DROP): continue
    for u in d["harmonization_units"]:
        for v in u["component_study_variables"]:
            p=v.split(".")[0]; coh=[c for c,ph in PHS.items() if ph==p]
            if coh: units[(d["name"],coh[0])].add(v.split(".")[4])
    defs[d["name"]]={"concept":d["name"],"description":d["description"],"data_type":d["data_type"],"units":d["measurement_units"],
                     "encoded_values":d.get("encoded_values") or None,"requires_age_at_measurement":d["has_age_variable"]}
cats={}
for c,p in PHS.items():
    ds=sorted(glob.glob(f"{DD}/{p}.*"))
    cats[c]=pd.concat([parse_dir(x) for x in ds]).drop_duplicates("variable_id",keep="last")
    cats[c]=cats[c].drop(columns=["study"]); cats[c].insert(0,"cohort",c)
key=[]
for (con,coh),vs in sorted(units.items()):
    have=set(cats[coh].variable_id)
    if not vs<=have: print("skip (vars missing)",con,coh,len(vs-have)); continue
    key.append({"concept":con,"study":coh,"variables":sorted(vs)})
for d in defs.values(): d["cohorts_to_map"]=sorted(k["study"] for k in key if k["concept"]==d["concept"])
dl=[d for d in defs.values() if d["cohorts_to_map"]]
json.dump(dl,open(f"{OUT}/environment/data/target_concepts.json","w"),indent=1)
json.dump({"units":key},open(f"{OUT}/tests/hidden/key.json","w"),indent=1)
for c in PHS: cats[c].to_csv(f"{OUT}/environment/data/catalogs/{c}_variables.tsv.gz",sep="\t",index=False,compression="gzip"); print(c,len(cats[c]))
print(len(dl),"concepts",len(key),"pairs",sum(len(k["variables"]) for k in key),"variables")
print(collections.Counter(k["study"] for k in key))
