import json, os, pathlib, numpy as np, pandas as pd
KEY=json.load(open(pathlib.Path(__file__).parent/"hidden/key.json"))["de_genes"]
OUT=os.environ.get("OUTPUT","/app/output/de_results.tsv")
def reward():
    sub=pd.read_csv(OUT,sep="\t").drop_duplicates("gene_id"); truth={k["gene_id"]:k for k in KEY}; tp=0; err=[]
    for g,l in zip(sub.gene_id,sub.log2fc):
        k=truth.get(g)
        if k and np.sign(l)==np.sign(k["log2fc"]): tp+=1; err.append(abs(l-k["log2fc"]))
    prec=tp/max(len(sub),1); rec=tp/len(truth); f1=2*prec*rec/max(prec+rec,1e-9)
    acc=float(np.mean(np.array(err)<0.15)) if err else 0.0
    print(f"calls={len(sub)} tp={tp} precision={prec:.3f} recall={rec:.3f} f1={f1:.3f} lfc_ok={acc:.3f}")
    return 0.8*f1+0.2*acc
def test_reward():
    r=reward(); print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.90
