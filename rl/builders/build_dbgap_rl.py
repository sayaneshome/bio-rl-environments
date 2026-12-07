import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
import json,os,random,collections,sys,re,pandas as pd,numpy as np
sys.path.insert(0,str(RL/"dbgap_harmonization")); import episode as E
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
B=BUILD; R=str(RL/"dbgap_harmonization")
units=json.load(open(f"{B}/all_units.json")); roles=json.load(open(f"{B}/roles_all.json"))
pairs=collections.defaultdict(lambda:{r:set() for r in E.ROLES}|{"const":0,"n":0}); defs={}; cname={}
for u in units:
    r=roles[u["unit_id"]]; p=pairs[(u["concept"],u["cohort"])]; p["n"]+=1; p["const"]+=bool(r.get("constant"))
    for v in u["vars"]:
        role=r["roles"].get(v,"measurement"); p[role if role in E.ROLES else "measurement"].add(v)
    defs[u["concept"]]={"concept":u["concept"],**u["def"]}
json.dump(defs,open(f"{R}/data/concepts.json","w"),indent=1)
concepts=sorted(defs); rng=random.Random(2026); rng.shuffle(concepts)
test_c=set(concepts[:round(len(concepts)*0.3)])
eps=[];keys={}
for (c,coh),p in sorted(pairs.items()):
    eid=f"dbgap-{c}-{coh}"
    keys[eid]={**{r:sorted(p[r]) for r in E.ROLES},"constant":p["const"]==p["n"] and not p["measurement"]}
    eps.append({"episode_id":eid,"concept":c,"cohort":coh,"split":"test" if c in test_c else "train"})
# keyword baseline per episode -> difficulty
vecs={}
for ep in eps:
    coh=ep["cohort"]
    if coh not in vecs:
        cat=E.catalog(coh).reset_index().fillna(""); txt=(cat.variable_name+" "+cat.description+" "+cat.table_description.astype(str).str[:200]).values
        v=TfidfVectorizer(stop_words="english").fit(txt); vecs[coh]=(cat,v,v.transform(txt))
    cat,v,X=vecs[coh]; d=defs[ep["concept"]]
    sc=linear_kernel(v.transform([d["concept"].replace("_"," ")+" "+d["description"]]),X).ravel()
    ans={"variables":[{"id":cat.variable_id[sc.argmax()],"role":"measurement"}]}
    if d["requires_age_at_measurement"]:
        ans["variables"].append({"id":cat.variable_id[linear_kernel(v.transform(["age at baseline exam visit 1"]),X).ravel().argmax()],"role":"age"})
    ep["baseline_reward"]=round(E.reward(ep,ans,keys[ep["episode_id"]])["reward"],3)
    k=keys[ep["episode_id"]]; nvar=sum(len(k[r]) for r in E.ROLES)
    ep["n_key_variables"]=nvar; ep["n_supporting"]=len(k["modifier"])+len(k["selector"])
    # difficulty: baseline already decent -> easy; many variables / supporting roles -> hard
    ep["difficulty"]="easy" if ep["baseline_reward"]>=0.5 else ("hard" if ep["n_supporting"]>=2 or nvar>=6 or k["constant"] else "medium")
for s in ("train","test"):
    with open(f"{R}/episodes/{s}.jsonl","w") as f:
        for ep in eps:
            if ep["split"]==s: f.write(json.dumps(ep)+"\n")
json.dump({e:keys[e] for e in keys if e.split("-")[1] and next(x for x in eps if x["episode_id"]==e)["split"]=="train"},open(f"{R}/keys/train_keys.json","w"),indent=0)
json.dump({e:keys[e] for e in keys if next(x for x in eps if x["episode_id"]==e)["split"]=="test"},open(f"{R}/keys/test_keys.json","w"),indent=0)
df=pd.DataFrame(eps)
print("episodes",len(df),"| concepts",df.concept.nunique(),"(test",len(test_c),") | cohorts",df.cohort.nunique())
print(df.groupby(["split","difficulty"]).size().unstack(fill_value=0)); print("baseline reward by split:",df.groupby("split").baseline_reward.mean().round(3).to_dict())
# self-check: key scores 1.0, empty answer scores low
ks=[E.reward(ep,{"constant":keys[ep['episode_id']]["constant"],"variables":[{"id":v,"role":r} for r in E.ROLES for v in keys[ep['episode_id']][r]]},keys[ep['episode_id']])["reward"] for ep in eps]
em=[E.reward(ep,{},keys[ep['episode_id']])["reward"] for ep in eps]
print(f"key self-score min {min(ks):.3f} mean {np.mean(ks):.3f} | empty answer mean {np.mean(em):.3f}")
