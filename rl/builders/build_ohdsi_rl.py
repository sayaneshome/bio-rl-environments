import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
import json,os,sys,random,collections,numpy as np,pandas as pd
C=f"{BUILD}/ohdsi_cache"; R=str(RL/"ohdsi_phenotypes")
P=json.load(open(f"{C}/phenotypes.json")); D=json.load(open(f"{C}/details.json")); RC=json.load(open(f"{C}/counts.json")); A=json.load(open(f"{C}/ancestry.json"))
con=pd.DataFrame([{"concept_id":d["CONCEPT_ID"],"concept_name":d["CONCEPT_NAME"],"domain_id":d["DOMAIN_ID"],"vocabulary_id":d["VOCABULARY_ID"],
    "concept_class_id":d["CONCEPT_CLASS_ID"],"concept_code":d["CONCEPT_CODE"],"standard_concept":d.get("STANDARD_CONCEPT") or "",
    "record_count":int(RC.get(str(d["CONCEPT_ID"]),0) or 0)} for d in D]).drop_duplicates("concept_id").sort_values("concept_id")
con.to_csv(f"{R}/data/vocab_concepts.tsv.gz",sep="\t",index=False,compression="gzip")
rows=[(int(d),int(a)) for d,ancs in A.items() for a in set(ancs) if int(a)!=int(d)]
pd.DataFrame(rows,columns=["descendant_id","ancestor_id"]).to_csv(f"{R}/data/vocab_ancestry.tsv.gz",sep="\t",index=False,compression="gzip")
print("vocab concepts",len(con),"| standard",(con.standard_concept=="S").sum(),"| ancestry relations",len(rows))
sys.path.insert(0,R); import episode as E, vocab_lib
V=E._vocab(); U=V["U"]
eps=[];keys={};agree=[]
for i,p in enumerate(sorted(P,key=lambda p:p["cohortId"])):
    eid=f"ohdsi-{p['cohortId']:04d}"
    exp=vocab_lib.expand(p["items"],U,V["up"])
    srv=set(p["resolved"])&U; agree.append(len(exp&srv)/len(exp|srv) if exp|srv else 1)
    if not exp: continue
    top=max((it["concept_id"] for it in p["items"] if not it["isExcluded"]),key=lambda c:V["w"].get(c,0))
    keys[eid]={"items":p["items"],"expanded":sorted(exp),"library_cohort_id":p["cohortId"]}
    eps.append({"episode_id":eid,"name":p["name"],"description":p["description"],"library_status":p["status"],"peer_reviewed":p["reviewed"],
                "n_expert_items":len(p["items"]),"n_excluded_items":sum(it["isExcluded"] for it in p["items"]),"n_expanded_codes":len(exp),"_group":top})
print(f"episodes {len(eps)} | local vs server expansion agreement: mean {np.mean(agree):.3f}, share exact {np.mean([a==1 for a in agree]):.2f}")
# keyword baseline -> difficulty
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
sc=con[(con.standard_concept=="S")&(con.domain_id=="Condition")].reset_index(drop=True)
vec=TfidfVectorizer(ngram_range=(1,2)).fit(sc.concept_name); X=vec.transform(sc.concept_name)
for ep in eps:
    best=sc.concept_id[linear_kernel(vec.transform([ep["name"]]),X).ravel().argmax()]
    ep["baseline_reward"]=round(E.reward(ep,{"items":[{"concept_id":int(best),"includeDescendants":True}]},keys[ep["episode_id"]])["reward"],3)
    ep["difficulty"]="easy" if ep["baseline_reward"]>=0.6 else ("hard" if ep["baseline_reward"]<0.2 else "medium")
single=[e for e in eps if e["n_expert_items"]==1]; random.Random(5).shuffle(single); warm={e["episode_id"] for e in single[:40]}
print("dropping",len(single)-40,"single-concept phenotypes (keyword baseline solves them); keeping 40 as warm-up")
eps=[e for e in eps if e["n_expert_items"]>1 or e["episode_id"] in warm]
for e in eps: e["warmup"]=e["episode_id"] in warm
groups=sorted({e["_group"] for e in eps}); rng=random.Random(2026); rng.shuffle(groups); tg=set(groups[:round(len(groups)*0.3)])
for e in eps: e["split"]="test" if e.pop("_group") in tg else "train"
for s in ("train","test"):
    with open(f"{R}/episodes/{s}.jsonl","w") as f:
        for e in eps:
            if e["split"]==s: f.write(json.dumps(e)+"\n")
    json.dump({e["episode_id"]:keys[e["episode_id"]] for e in eps if e["split"]==s},open(f"{R}/keys/{s}_keys.json","w"))
df=pd.DataFrame(eps); print(df.groupby(["split","difficulty"]).size().unstack(fill_value=0)); print("baseline mean by split",df.groupby("split").baseline_reward.mean().round(3).to_dict())
ks=[E.reward(e,{"items":keys[e["episode_id"]]["items"]},keys[e["episode_id"]])["reward"] for e in eps]; em=[E.reward(e,{},keys[e["episode_id"]])["reward"] for e in eps]
print(f"key self-score min {min(ks):.3f} mean {np.mean(ks):.3f} | empty mean {np.mean(em):.3f} | median expanded codes {df.n_expanded_codes.median():.0f}")
print("data size MB:",round(sum(os.path.getsize(f"{R}/data/{f}") for f in os.listdir(f"{R}/data"))/1e6,1))
