import os, pathlib
RL = pathlib.Path(__file__).resolve().parent.parent  # rl/
BUILD = os.environ.get("BIO_RL_BUILD", os.path.expanduser("~/bio_rl_build"))  # scratch: caches, labels
RAW = os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw"))  # downloaded public sources
"""Hierarchy for the OHDSI env: descendants (within the universe) of every concept used in any library concept set.
Cached per block; prints progress; safe to re-run."""
import json,os,time,requests,pandas as pd
C=f"{BUILD}/ohdsi_cache"; B=f"{C}/anc_blocks"; os.makedirs(B,exist_ok=True)
V="https://atlas-demo.ohdsi.org/WebAPI/vocabulary/ATLASPROD"; H={"User-Agent":"bio-rl-env-builder","Content-Type":"application/json"}
D=json.load(open(f"{C}/details.json")); P=json.load(open(f"{C}/phenotypes.json"))
U=sorted(d["CONCEPT_ID"] for d in D if d.get("STANDARD_CONCEPT")=="S")
cat=pd.read_csv(str(RL.parent/"ohdsi/environments/ohdsi-phenotype-conceptsets/environment/data/concept_catalog.tsv.gz"),sep="\t")
Us=set(U); ANC=sorted((set(cat.concept_id)|{i["concept_id"] for p in P for i in p["items"]})&Us)
print("ancestor candidates",len(ANC),"| descendant universe",len(U),flush=True)
blocks=[(i,j) for i in range(0,len(ANC),500) for j in range(0,len(U),20000)]
t0=time.time()
for n,(i,j) in enumerate(blocks):
    f=f"{B}/{i}_{j}.json"
    if os.path.exists(f): continue
    for a in range(5):
        try:
            r=requests.post(V+"/lookup/identifiers/ancestors",json={"ancestors":ANC[i:i+500],"descendants":U[j:j+20000]},headers=H,timeout=300)
            if r.ok: json.dump(r.json(),open(f,"w")); break
        except Exception: pass
        time.sleep(5*(a+1))
    else: raise SystemExit(f"FAILED block {i},{j}")
    if n%10==0: print(f"block {n+1}/{len(blocks)}  {(time.time()-t0)/60:.1f} min",flush=True)
anc={}
for fn in os.listdir(B):
    for d,a in json.load(open(f"{B}/{fn}")).items(): anc.setdefault(d,set()).update(a)
json.dump({d:sorted(a) for d,a in anc.items()},open(f"{C}/ancestry.json","w")); print("DONE ancestry concepts",len(anc),"relations",sum(len(a) for a in anc.values()),flush=True)
