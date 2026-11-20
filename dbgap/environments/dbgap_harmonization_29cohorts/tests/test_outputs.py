"""Role-scored grader. Pairs with curator supporting variables: 0.2 age + 0.5 measurement + 0.3 supporting (modifier+selector Jaccard). Pairs without: 0.25 age + 0.75 measurement, minus 0.1 if spurious supporting variables are listed."""
import json,os,glob,pandas as pd
ROLES=("measurement","modifier","selector","age")
def load_cats(d): return {os.path.basename(f).replace("_variables.tsv.gz",""):pd.read_csv(f,sep="\t",low_memory=False).set_index("variable_id") for f in glob.glob(f"{d}/*_variables.tsv.gz")}
J=lambda a,b: len(a&b)/len(a|b) if a|b else 1.0
def score_pair(c,k,sub):
    got={r:set() for r in ROLES}
    for x in (sub or {}).get("variables",[]):
        v=str(x.get("id","")).split(".")[0]; r=x.get("role","measurement")
        if v in c.index and r in got: got[r].add(v)
    ka=set(k["age"])
    if ka:
        kn=[float(c.at[v,"n"]) for v in ka if pd.notna(c.at[v,"n"])]
        ok=lambda v: v in ka or (pd.notna(c.at[v,"n"]) and any(abs(float(c.at[v,"n"])-x)/x<0.02 for x in kn if x))
        sa=1.0 if got["age"] and all(ok(v) for v in got["age"]) and len(got["age"])>=len(ka) else (0.5 if any(ok(v) for v in got["age"]) else 0.0)
    else: sa=1.0 if not got["age"] else 0.5
    km=set(k["measurement"])
    if k["constant"]: sm=1.0 if (sub or {}).get("constant") and not got["measurement"] else 0.0
    else:
        kt={c.at[v,"table_id"] for v in km}; pt={c.at[v,"table_id"] for v in got["measurement"]}
        sm=0.5*J(kt,pt)+0.5*J(km,got["measurement"])
    ks=set(k["modifier"])|set(k["selector"]); ps=got["modifier"]|got["selector"]
    if ks:
        ss=J(ks,ps); return 0.2*sa+0.5*sm+0.3*ss, {"age":sa,"measurement":sm,"supporting":ss}
    # curators used no supporting variables: weight moves to age/measurement; spurious ones cost 0.1
    return 0.25*sa+0.75*sm-(0.1 if ps else 0.0), {"age":sa,"measurement":sm,"supporting":float("nan")}
def evaluate(data_dir,key_file,out_file):
    cats=load_cats(f"{data_dir}/catalogs"); key=json.load(open(key_file))["units"]
    sub={(m["concept"],m["cohort"]):m for m in json.load(open(out_file))["mappings"]}
    rows=[]
    for k in key:
        s,d=score_pair(cats[k["study"]],k,sub.get((k["concept"],k["study"])))
        rows.append({"concept":k["concept"],"cohort":k["study"],"score":s,**d})
    return pd.DataFrame(rows)

import pathlib
HERE=pathlib.Path(__file__).parent
DATA=os.environ.get("DATA",str(HERE.parent/"environment/data")); OUT=os.environ.get("OUTPUT","/app/output/harmonization.json")
def test_reward():
    df=evaluate(DATA,HERE/"hidden/key.json",OUT); r=df.score.mean()
    print(f"age={df.age.mean():.3f} measurement={df.measurement.mean():.3f} supporting={df.supporting.mean():.3f}")
    print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.70
