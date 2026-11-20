"""Step 1: choose the a-priori hard set and write per-unit records for role labelling."""
import json,glob,os,collections,re,pandas as pd
from parse import parse_dir
H=os.environ.get("TOPMED_DOCS","data_raw/topmed-dcc-harmonized-phenotypes/harmonized-variable-documentation"); DD=os.environ.get("DBGAP_DD","data_raw/dd")
HARD=re.compile(r"^(race_us|hispanic_or_latino|hispanic_subgroup|current_smoker_baseline|ever_smoker_baseline|antihypertensive_meds|lipid_lowering_medication|fasting_lipids|sleep_duration)_\d$|_prior_\d$|_incident_\d$|^vte_|^chd_death|followup_start_age")
NAMES={"phs000280":"ARIC","phs000285":"CARDIA","phs000287":"CHS","phs000286":"JHS","phs000209":"MESA","phs000007":"FHS","phs000200":"WHI","phs000810":"HCHS_SOL"}
units=[];phsunit=collections.defaultdict(collections.Counter)
for f in sorted(glob.glob(f"{H}/*/*.json")):
    d=json.load(open(f))
    if not HARD.search(d["name"]): continue
    for u in d["harmonization_units"]:
        ph=sorted({v.split(".")[0] for v in u["component_study_variables"]})
        if len(ph)!=1: continue
        phsunit[ph[0]][re.split(r"_",u["name"])[0]]+=1
        units.append({"concept":d["name"],"unit":u["name"],"phs":ph[0],"vars":[v.split(".")[4] for v in u["component_study_variables"]],"code":u["harmonization_function"],
                      "def":{"description":d["description"],"data_type":d["data_type"],"units":d["measurement_units"],"encoded_values":d.get("encoded_values") or None,"requires_age_at_measurement":d["has_age_variable"]}})
for p,c in phsunit.items(): NAMES.setdefault(p,c.most_common(1)[0][0])
NAMES.update({"phs000289":"Mayo_VTE_GENEVA","phs001402":"Mayo_VTE_TOPMed"})
cats={}
for p in {u["phs"] for u in units}:
    ds=sorted(glob.glob(f"{DD}/{p}.*"))
    if not ds: continue
    cats[p]=pd.concat([parse_dir(x) for x in ds]).drop_duplicates("variable_id",keep="last").set_index("variable_id")
keep=[];miss=collections.Counter()
for u in units:
    c=cats.get(u["phs"])
    if c is None or not set(u["vars"])<=set(c.index): miss[NAMES[u["phs"]]]+=1; continue
    u["cohort"]=NAMES[u["phs"]]; u["unit_id"]=f'{u["concept"]}|{u["unit"]}'
    u["var_info"]={v:f'{c.at[v,"table_name"]} | {c.at[v,"variable_name"]} | {str(c.at[v,"description"])[:120]}' for v in u["vars"]}
    keep.append(u)
json.dump(keep,open("roles/hard_units.json","w"),indent=1); json.dump(NAMES,open("roles/names.json","w"))
pairs={(u["concept"],u["cohort"]) for u in keep}
print(len(keep),"units ->",len(pairs),"pairs;",len({u["concept"] for u in keep}),"concepts; dropped (vars not in catalogs):",dict(miss))
print(collections.Counter(c for _,c in pairs))
json.dump([{"unit_id":u["unit_id"],"variables":u["var_info"],"code":u["code"][:6000]} for u in keep],open("roles/to_label.json","w"))
