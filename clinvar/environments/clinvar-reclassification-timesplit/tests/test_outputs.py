import json, os, pathlib, numpy as np, pandas as pd
KEY={str(k["VariationID"]):k["label"] for k in json.load(open(pathlib.Path(__file__).parent/"hidden/key.json"))["variants"]}
OUT=os.environ.get("OUTPUT","/app/output/predictions.tsv")
def auroc(y,s):
    o=np.argsort(s); r=np.empty(len(s)); r[o]=np.arange(1,len(s)+1); n1=y.sum(); n0=len(y)-n1
    return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else float("nan")
def test_reward():
    d=pd.read_csv(OUT,sep="\t",dtype={"VariationID":str}).drop_duplicates("VariationID").set_index("VariationID")
    ids=list(KEY); y=np.array([KEY[i]=="pathogenic" for i in ids])
    pred=np.array([str(d.prediction.get(i,"")).strip().lower() for i in ids])
    ba=np.mean([np.mean(pred[y]=="pathogenic"),np.mean(pred[~y]=="benign")])
    p=pd.to_numeric(pd.Series([d.p_pathogenic.get(i,np.nan) if "p_pathogenic" in d else np.nan for i in ids]),errors="coerce").fillna(0.5).values
    print(f"balanced_accuracy={ba:.3f} AUROC={auroc(y.astype(int),p):.3f} missing={sum(i not in d.index for i in ids)}")
    print(f"REWARD {ba:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{ba:.4f}")
    assert ba>=0.85
