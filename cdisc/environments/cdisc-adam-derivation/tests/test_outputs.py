import json, os, pathlib, numpy as np, pandas as pd
H=pathlib.Path(__file__).parent/"hidden"; T=json.load(open(H/"targets.json"))
OUT=os.environ.get("OUTPUT_DIR", os.path.dirname(os.environ.get("OUTPUT","/app/output/adsl.csv")))
DATES={"TRTSDT","TRTEDT","DISONSDT","VISIT1DT","RFENDT","ASTDT","AENDT"}
EQUIV={"BMIBLGR1":{">30":">=30"}}
def norm(v,var):
    if v is None or (isinstance(v,float) and np.isnan(v)): return ""
    s=str(v).strip()
    if s.lower() in ("nan","none","."): return ""
    if var in DATES:
        try: return str(int(round(float(s))))
        except ValueError:
            try: return str((pd.Timestamp(s[:10])-pd.Timestamp("1960-01-01")).days)
            except Exception: return s
    s=s.upper(); return EQUIV.get(var,{}).get(s.lower(),s) if var in EQUIV else s
def same(a,b,var):
    a,b=norm(a,var),norm(b,var)
    if a==b: return True
    try: fa,fb=float(a),float(b); return abs(fa-fb)<=max(0.051,0.005*abs(fb))
    except ValueError: return False
def score(keyf,outf,keys,vars_):
    k=pd.read_csv(H/keyf,dtype=str,keep_default_na=False)
    try: o=pd.read_csv(outf,dtype=str,keep_default_na=False)
    except Exception: return 0.0,{v:0.0 for v in vars_}
    o.columns=[c.upper() for c in o.columns]
    if not set(keys)<=set(o.columns): return 0.0,{v:0.0 for v in vars_}
    for c in keys: k[c]=k[c].map(lambda x:str(int(float(x))) if c=="AESEQ" and x else x); o[c]=o[c].map(lambda x:str(int(float(x))) if c=="AESEQ" and x not in ("",None) else x)
    m=k.merge(o.drop_duplicates(keys),on=keys,how="left",suffixes=("","_o"),indicator=True)
    per={}
    for v in vars_:
        if v+"_o" not in m and v not in o.columns: per[v]=0.0; continue
        col=v+"_o" if v+"_o" in m else v
        per[v]=float(np.mean([(r=="both") and same(a,b,v) for a,b,r in zip(m[col],m[v],m["_merge"])]))
    return float(np.mean(list(per.values()))),per
def test_reward():
    s1,p1=score("adsl_key.csv",os.path.join(OUT,"adsl.csv"),["USUBJID"],T["ADSL"])
    s2,p2=score("adae_key.csv",os.path.join(OUT,"adae.csv"),["USUBJID","AESEQ"],T["ADAE"])
    r=0.6*s1+0.4*s2
    print(f"ADSL={s1:.3f} ADAE={s2:.3f}"); print("weakest:",sorted({**{'ADSL.'+k:v for k,v in p1.items()},**{'ADAE.'+k:v for k,v in p2.items()}}.items(),key=lambda x:x[1])[:8])
    print(f"REWARD {r:.3f}"); open(os.environ.get("REWARD_FILE","/tmp/reward.txt"),"w").write(f"{r:.4f}")
    assert r>=0.90
