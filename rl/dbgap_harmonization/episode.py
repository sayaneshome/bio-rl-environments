"""dbGaP harmonization episodes: one (concept, cohort) pair per episode. Reward = role-scored match to TOPMed curators."""
import json,os,re,random,shutil,pathlib,functools,pandas as pd
HERE=pathlib.Path(__file__).parent
J=lambda a,b: len(a&b)/len(a|b) if a|b else 1.0
ROLES=("measurement","modifier","selector","age")
_cats={}
def catalog(cohort):
    if cohort not in _cats: _cats[cohort]=pd.read_csv(HERE/f"data/catalogs/{cohort}_variables.tsv.gz",sep="\t",low_memory=False).set_index("variable_id")
    return _cats[cohort]
# ---------- variants: same expert answer, different surface ----------
def sample_variant(base_id,seed):
    """Deterministic variant settings for (episode, seed)."""
    r=random.Random(f"{base_id}|{seed}")
    return {"seed":seed,"obfuscate_ids":True,"shuffle_rows":True,"neutral_concept_name":r.random()<0.5,
            "drop_irrelevant_fraction":r.choice([0.0,0.0,0.3,0.6]),"mask_variable_names":r.random()<0.2}
@functools.lru_cache(maxsize=64)
def _id_maps(episode_id,cohort):
    """Original -> random IDs for variables and tables (deterministic per variant episode)."""
    c=catalog(cohort); r=random.Random(f"ids|{episode_id}")
    vids=sorted(c.index); tids=sorted(set(c.table_id.dropna()))
    vn=r.sample(range(10**6,10**7),len(vids)); tn=r.sample(range(10**4,10**5),len(tids))
    return {v:f"var{n}" for v,n in zip(vids,vn)},{t:f"tbl{n}" for t,n in zip(tids,tn)}
def _variant_catalog(ep,key):
    v=ep["variant"]; c=catalog(ep["cohort"]).reset_index(); r=random.Random(f"rows|{ep['episode_id']}")
    keyvars={x for role in ROLES for x in key[role]}
    if v["drop_irrelevant_fraction"]:
        keep=[(vid in keyvars) or r.random()>=v["drop_irrelevant_fraction"] for vid in c.variable_id]; c=c[keep]
    if v["obfuscate_ids"]:
        vm,tm=_id_maps(ep["episode_id"],ep["cohort"]); allm={**vm,**tm}
        sub=lambda s: re.sub(r"ph[vt]\d{5,}",lambda m: allm.get(m.group(0),m.group(0)),s) if isinstance(s,str) else s
        c["variable_id"]=c.variable_id.map(vm); c["table_id"]=c.table_id.map(tm).fillna(c.table_id)
        for col in ("description","comment","table_description"): c[col]=c[col].map(sub)
    if v["mask_variable_names"]: c["variable_name"]=""
    if v["shuffle_rows"]: c=c.sample(frac=1,random_state=r.randrange(10**6))
    return c
def make_workspace(ep,work,key=None):
    work=pathlib.Path(work); (work/"data").mkdir(parents=True,exist_ok=True); (work/"output").mkdir(exist_ok=True)
    d=json.load(open(HERE/"data/concepts.json"))[ep["concept"]]; name=ep["concept"]; v=ep.get("variant")
    if v:
        _variant_catalog(ep,key).to_csv(work/f"data/{ep['cohort']}_variables.tsv.gz",sep="\t",index=False,compression="gzip")
        if v["neutral_concept_name"]: name="target_phenotype"; d={**d,"concept":name}
    else:
        shutil.copy(HERE/f"data/catalogs/{ep['cohort']}_variables.tsv.gz",work/"data/")
    json.dump(d,open(work/"data/concept.json","w"),indent=1)
    shutil.copy(HERE/"tools/search_catalog.py",work/"search_catalog.py")
    t=(HERE/"instruction_template.md").read_text()
    if v and v["obfuscate_ids"]: t=t.replace("phv00000001","var1234567").replace("phv00000002","var7654321").replace("phv00012345","var1234567")
    (work/"instruction.md").write_text(t.replace("{COHORT}",ep["cohort"]).replace("{CONCEPT}",name))
    return work
def _unmap(ep,answer):
    if not (ep.get("variant") or {}).get("obfuscate_ids") or not answer: return answer
    vm,_=_id_maps(ep["episode_id"],ep["cohort"]); inv={b:a for a,b in vm.items()}
    return {**answer,"variables":[{**x,"id":inv.get(str(x.get("id","")).strip(),"?")} for x in answer.get("variables",[]) if isinstance(x,dict)]}
def reward(ep,answer,key):
    answer=_unmap(ep,answer); c=catalog(ep["cohort"]); k=key
    got={r:set() for r in ROLES}
    for x in (answer or {}).get("variables",[]):
        v=str(x.get("id","")).split(".")[0]; r=x.get("role")
        if v in c.index and r in got: got[r].add(v)
    if not got["measurement"] and not (answer or {}).get("constant"):   # no attempt at the value: no free age credit
        return {"reward":0.0,"age":0.0,"measurement":0.0,"supporting":0.0}
    ka=set(k["age"])
    if ka:
        kn=[float(c.at[v,"n"]) for v in ka if pd.notna(c.at[v,"n"])]
        ok=lambda v: v in ka or (pd.notna(c.at[v,"n"]) and any(abs(float(c.at[v,"n"])-x)/x<0.02 for x in kn if x))
        sa=1.0 if got["age"] and all(ok(v) for v in got["age"]) and len(got["age"])>=len(ka) else (0.5 if any(ok(v) for v in got["age"]) else 0.0)
    else: sa=1.0 if not got["age"] else 0.5
    km=set(k["measurement"])
    if k["constant"]: sm=1.0 if (answer or {}).get("constant") and not got["measurement"] else 0.0
    else:
        kt={c.at[v,"table_id"] for v in km}; pt={c.at[v,"table_id"] for v in got["measurement"]}
        sm=0.5*J(kt,pt)+0.5*J(km,got["measurement"])
    ks=set(k["modifier"])|set(k["selector"]); ps=got["modifier"]|got["selector"]
    if ks:
        ss=J(ks,ps); return {"reward":0.2*sa+0.5*sm+0.3*ss,"age":sa,"measurement":sm,"supporting":ss}
    return {"reward":max(0.0,0.25*sa+0.75*sm-(0.1 if ps else 0.0)),"age":sa,"measurement":sm,"supporting":None}
OUTPUT_FILE="output/answer.json"
def key_in_episode_ids(ep, key):
    """The curator answer written in this episode's (possibly obfuscated) IDs: for self-checks."""
    vm = _id_maps(ep["episode_id"], ep["cohort"])[0] if (ep.get("variant") or {}).get("obfuscate_ids") else None
    return {"constant": key["constant"], "variables": [{"id": vm[x] if vm else x, "role": r} for r in ROLES for x in key[r]]}
