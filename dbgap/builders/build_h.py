import json,glob,os,shutil,pandas as pd
from parse import parse_dir
H=os.environ.get("TOPMED_DOCS","data_raw/topmed-dcc-harmonized-phenotypes/harmonized-variable-documentation")
DD=os.environ.get("DBGAP_DD","data_raw/dd"); OUT=os.environ.get("OUT_DIR","build/dbgap-phenotype-harmonization")
STUD={"ARIC":"phs000280","CARDIA":"phs000285","CHS":"phs000287","JHS":"phs000286","MESA":"phs000209"}
CONCEPTS=["bp_systolic_1","antihypertensive_meds_1","current_smoker_baseline_1","ever_smoker_baseline_1","fasting_lipids_1","ldl_1",
          "lipid_lowering_medication_1","mi_prior_1","pad_prior_1","cimt_1","crp_1","sleep_duration_1"]
if os.path.exists(OUT): shutil.rmtree(OUT)
for x in ("environment/data/catalogs","tests/hidden","solution"): os.makedirs(f"{OUT}/{x}")
key=[];defs=[]
for f in glob.glob(f"{H}/*/*.json"):
    d=json.load(open(f))
    if d["name"] not in CONCEPTS: continue
    us=[u for u in d["harmonization_units"] if u["name"] in STUD]
    defs.append({"concept":d["name"],"description":d["description"],"data_type":d["data_type"],"units":d["measurement_units"],
                 "encoded_values":d.get("encoded_values") or None,"requires_age_at_measurement":d["has_age_variable"],
                 "studies_to_map":sorted(u["name"] for u in us)})
    for u in us:
        key.append({"concept":d["name"],"study":u["name"],"variables":sorted(v.split(".")[4] for v in u["component_study_variables"]),
                    "n_harmonized_inputs":len(u["component_harmonized_variables"])})
defs.sort(key=lambda x:CONCEPTS.index(x["concept"]))
json.dump(defs,open(f"{OUT}/environment/data/target_concepts.json","w"),indent=1)
json.dump({"units":key},open(f"{OUT}/tests/hidden/key.json","w"),indent=1)
allv=set(v for k in key for v in k["variables"])
for s,phs in STUD.items():
    c=pd.concat([parse_dir(d) for d in sorted(glob.glob(f"{DD}/{phs}.*"))]).drop_duplicates("variable_id",keep="last")
    c=c.drop(columns=["study"]); c.insert(0,"cohort",s)
    c.to_csv(f"{OUT}/environment/data/catalogs/{s}_variables.tsv.gz",sep="\t",index=False,compression="gzip")
    have=set(c.variable_id); kv=[v for k in key if k["study"]==s for v in k["variables"]]
    print(s,len(c),"vars; key vars present",sum(v in have for v in kv),"/",len(kv))
print(len(key),"units;",sum(k["n_harmonized_inputs"]>0 for k in key),"with harmonized inputs")
