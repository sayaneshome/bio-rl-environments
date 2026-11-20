import json, os, pathlib
KEY={s["sample_id"]:s["contaminants"] for s in json.load(open(pathlib.Path(__file__).parent/"hidden/key.json"))["samples"]}
OUT=os.environ.get("OUTPUT","/app/output/contamination.json")
def reward():
    sub={s["sample_id"]:s.get("contaminants",{}) for s in json.load(open(OUT))["samples"]}
    tot=0
    for sid,k in KEY.items():
        p={t:f for t,f in sub.get(sid,{}).items() if f>=0.005}
        d=set(p)==set(k); s=0.5*d
        if k: s+=0.5*sum(abs(p.get(t,0)-f)<=max(0.01,0.25*f) for t,f in k.items())/len(k)
        else: s+=0.5*d
        tot+=s
    return tot/len(KEY)
def test_reward():
    r=reward(); print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.85
