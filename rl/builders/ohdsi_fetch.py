import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Step 1 (OHDSI): pick eligible phenotypes, expand expert concept sets on the public OHDSI WebAPI, and cache
hierarchy, network record counts and concept details for the concept universe. Cached; safe to re-run."""
import json,os,re,time,random,requests,pandas as pd
L=f"{RAW}/PhenotypeLibrary/inst"; C=f"{BUILD}/ohdsi_cache"
W="https://atlas-demo.ohdsi.org/WebAPI"; V=W+"/vocabulary/ATLASPROD"; H={"User-Agent":"bio-rl-env-builder","Content-Type":"application/json"}
def post(url,body):
    for a in range(5):
        try:
            r=requests.post(url,json=body,headers=H,timeout=180)
            if r.ok: time.sleep(0.15); return r.json()
        except Exception as e: pass
        time.sleep(3*(a+1))
    raise RuntimeError(url)
def cached(name,fn):
    f=f"{C}/{name}.json"
    if os.path.exists(f): return json.load(open(f))
    x=fn(); json.dump(x,open(f,"w")); return x
meta=pd.read_csv(f"{L}/Cohorts.csv",encoding="utf-8-sig")
cand=[]
for r in meta.itertuples():
    try: j=json.loads(open(f"{L}/cohorts/{int(r.cohortId)}.json",encoding="utf-8-sig").read())
    except Exception: continue
    if r.status=="Withdrawn" or not isinstance(r.logicDescription,str) or len(r.logicDescription)<40: continue
    pcs=j["PrimaryCriteria"]["CriteriaList"]
    if not pcs or not all(list(p.keys())[0]=="ConditionOccurrence" for p in pcs): continue
    ids={p["ConditionOccurrence"].get("CodesetId") for p in pcs}
    sets=[c for c in j["ConceptSets"] if c["id"] in ids]
    items=[it for c in sets for it in c["expression"]["items"]]
    if not 1<=len(items)<=80: continue
    cand.append({"cohortId":int(r.cohortId),"name":re.sub(r"^(\[[A-Z]\])+\s*","",re.sub(r"\s*\([^)]*\)\s*$","",r.cohortName)).strip(),
                 "status":r.status,"reviewed":isinstance(r.peerReviewers,str),"description":r.logicDescription.strip(),
                 "expressions":[c["expression"] for c in sets],
                 "items":[{"concept_id":it["concept"]["CONCEPT_ID"],"includeDescendants":bool(it.get("includeDescendants")),"isExcluded":bool(it.get("isExcluded"))} for it in items]})
seen=set(); pick=[]
for c in sorted(cand,key=lambda c:(not c["reviewed"],c["status"]!="Accepted",c["cohortId"])):
    sig=frozenset((i["concept_id"],i["isExcluded"],i["includeDescendants"]) for i in c["items"])
    if sig in seen: continue
    seen.add(sig); pick.append(c)
print("eligible",len(cand),"| distinct",len(pick),flush=True)
for n,c in enumerate(pick):
    c["resolved"]=sorted(set().union(*[cached(f"res_{c['cohortId']}_{i}",lambda e=e: post(V+"/resolveConceptSetExpression",e)) for i,e in enumerate(c["expressions"])]))
    noex=[{"items":[it for it in e["items"] if not it.get("isExcluded")]} for e in c["expressions"]]
    c["resolved_noexcl"]=sorted(set().union(*[cached(f"rnx_{c['cohortId']}_{i}",lambda e=e: post(V+"/resolveConceptSetExpression",e)) for i,e in enumerate(noex)]))
    if n%25==0: print("resolved",n,"/",len(pick),flush=True)
pick=[c for c in pick if c["resolved"]]
json.dump(pick,open(f"{C}/phenotypes.json","w"))
cat=pd.read_csv(str(RL.parent/"ohdsi/environments/ohdsi-phenotype-conceptsets/environment/data/concept_catalog.tsv.gz"),sep="\t")
U=sorted(set(cat.concept_id)|{x for c in pick for x in c["resolved_noexcl"]}|{i["concept_id"] for c in pick for i in c["items"]})
print("phenotypes with resolved sets",len(pick),"| concept universe",len(U),flush=True)
def details():
    out=[]
    for i in range(0,len(U),1000): out+=post(V+"/lookup/identifiers",U[i:i+1000])
    return out
D=cached("details",details); print("details",len(D),flush=True)
def counts():
    out={}
    for i in range(0,len(U),1000):
        for d in post(W+"/cdmresults/ATLASPROD/conceptRecordCount",U[i:i+1000]):
            for k,v in d.items(): out[k]=v[1]
    return out
RC=cached("counts",counts); print("counts",len(RC),flush=True)
def ancestry():
    anc={}
    for i in range(0,len(U),1500):
        t=time.time(); m=post(V+"/lookup/identifiers/ancestors",{"ancestors":U[i:i+1500],"descendants":U})
        for d,a in m.items(): anc.setdefault(d,[]).extend(a)
        print(f"  ancestry chunk {i//1500+1}/{-(-len(U)//1500)} {time.time()-t:.1f}s",flush=True)
    return anc
A=cached("ancestry",ancestry); print("concepts with ancestors in universe",len(A),"| relations",sum(len(v) for v in A.values()))
