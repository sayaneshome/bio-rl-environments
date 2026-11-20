import json, os, pathlib, numpy as np
KEY=json.load(open(pathlib.Path(__file__).parent/"hidden/key.json"))["phenotypes"]
OUT=os.environ.get("OUTPUT","/app/output/concept_sets.json")
J=lambda a,b: len(a&b)/len(a|b) if a|b else 1.0
def score_one(k,sub):
    ki={i["concept_id"]:i["includeDescendants"] for i in k["items"] if not i["isExcluded"]}
    ke={i["concept_id"]:i["includeDescendants"] for i in k["items"] if i["isExcluded"]}
    si,se={},{}
    for it in (sub or {}).get("items",[]):
        try: cid=int(it["concept_id"])
        except Exception: continue
        (se if it.get("isExcluded") else si)[cid]=bool(it.get("includeDescendants",True))
    s_inc=J(set(ki),set(si)); s_exc=J(set(ke),set(se))
    matched=[(ki[c],si[c]) for c in set(ki)&set(si)]+[(ke[c],se[c]) for c in set(ke)&set(se)]
    s_desc=np.mean([a==b for a,b in matched]) if matched else 0.0
    return 0.6*s_inc+0.2*s_exc+0.2*s_desc, (s_inc,s_exc,s_desc)
def test_reward():
    sub={p["phenotype_id"]:p for p in json.load(open(OUT))["phenotypes"]}
    res=[score_one(k,sub.get(k["phenotype_id"])) for k in KEY]
    r=float(np.mean([x[0] for x in res])); inc,exc,desc=np.mean([x[1] for x in res],axis=0)
    print(f"included={inc:.3f} excluded={exc:.3f} descendants={desc:.3f}"); print(f"REWARD {r:.3f}")
    open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.70
