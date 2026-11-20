import json,glob,os,shutil,collections,pandas as pd
from parse import parse_dir
DD=os.environ.get("DBGAP_DD","data_raw/dd"); OUT=os.environ.get("OUT_DIR","build/dbgap-harmonization-roles")
units=json.load(open("roles/hard_units.json")); roles=json.load(open("roles/roles.json")); NAMES=json.load(open("roles/names.json"))
if os.path.exists(OUT): shutil.rmtree(OUT)
for x in ("environment/data/catalogs","tests/hidden","solution"): os.makedirs(f"{OUT}/{x}")
pairs=collections.defaultdict(lambda:{"measurement":set(),"modifier":set(),"selector":set(),"age":set(),"const_units":0,"units":0})
defs={};unl=0
for u in units:
    r=roles.get(u["unit_id"])
    if not r: unl+=1; continue
    p=pairs[(u["concept"],u["cohort"])]; p["units"]+=1; p["const_units"]+=bool(r.get("constant"))
    for v in u["vars"]:
        role=r["roles"].get(v,"measurement")
        if role not in p: role="measurement"
        p[role].add(v)
    defs[u["concept"]]=u["def"]|{"concept":u["concept"]}
key=[]
for (c,coh),p in sorted(pairs.items()):
    key.append({"concept":c,"study":coh,**{k:sorted(p[k]) for k in ("measurement","modifier","selector","age")},
                "constant":p["const_units"]==p["units"] and not p["measurement"]})
for d in defs.values(): d["cohorts_to_map"]=sorted(k["study"] for k in key if k["concept"]==d["concept"])
json.dump(sorted(defs.values(),key=lambda d:d["concept"]),open(f"{OUT}/environment/data/target_concepts.json","w"),indent=1)
json.dump({"units":key},open(f"{OUT}/tests/hidden/key.json","w"),indent=1)
used={k["study"] for k in key}; inv={v:k for k,v in NAMES.items()}
for coh in sorted(used):
    p=inv[coh]; c=pd.concat([parse_dir(x) for x in sorted(glob.glob(f"{DD}/{p}.*"))]).drop_duplicates("variable_id",keep="last")
    c=c.drop(columns=["study"]); c.insert(0,"cohort",coh); c.to_csv(f"{OUT}/environment/data/catalogs/{coh}_variables.tsv.gz",sep="\t",index=False,compression="gzip")
rc=collections.Counter(); [rc.update({r:len(k[r]) for r in ("measurement","modifier","selector","age")}) for k in key]
print(len(key),"pairs,",len(used),"cohorts, unlabelled units:",unl,"| role counts",dict(rc),"| constant pairs",sum(k["constant"] for k in key))
