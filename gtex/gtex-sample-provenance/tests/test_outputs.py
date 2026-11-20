import json, os, pathlib
KEY=json.load(open(pathlib.Path(__file__).parent/"hidden/key.json"))["mislabelled"]
OUT=os.environ.get("OUTPUT","/app/output/provenance.json")
def reward():
    sub={f["sample_id"]:f for f in json.load(open(OUT))["flagged"]}
    truth={k["sample_id"]:k for k in KEY}; score=0
    for sid,k in truth.items():
        if sid not in sub: continue
        f=sub[sid]; ok=f.get("true_donor")==k["true_donor"]
        if ok and k["true_donor"]=="mixture": ok=sorted(f.get("components",[]))==sorted(k["components"])
        score+=1 if ok else 0.5
    fp=len(set(sub)-set(truth))
    return score/(len(truth)+fp)
def test_reward():
    r=reward(); print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.90
