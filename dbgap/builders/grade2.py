"""Role-based grader: age variable (visit-equivalent accepted), source tables, exact variables."""
import json, sys, re, pandas as pd, glob, os
def load_cats(dirpath):
    return {os.path.basename(f).replace("_variables.tsv.gz",""):pd.read_csv(f,sep="\t",low_memory=False).set_index("variable_id")
            for f in glob.glob(f"{dirpath}/*_variables.tsv.gz")}
AGE=re.compile(r"\bage\b",re.I)
def is_age(c,v): return v in c.index and bool(AGE.search(str(c.at[v,"description"])+" "+str(c.at[v,"variable_name"]))) and "stage" not in str(c.at[v,"description"]).lower()[:0]
def score_unit(c,key,pred):
    kage=[v for v in key if is_age(c,v)]; kmeas=[v for v in key if v not in kage]
    pred=[v for v in pred if v in c.index]
    page=[v for v in pred if is_age(c,v)]; pmeas=[v for v in pred if v not in page]
    # age: exact, or an age variable with n within 2% of the key's (same visit population)
    if kage:
        kn=[float(c.at[v,"n"]) if pd.notna(c.at[v,"n"]) else None for v in kage]
        def ok(v):
            if v in kage: return True
            n=c.at[v,"n"]
            return pd.notna(n) and any(x and abs(float(n)-x)/x<0.02 for x in kn)
        sa=1.0 if page and all(ok(v) for v in page) and len(page)>=len(kage) else (0.5 if any(ok(v) for v in page) else 0.0)
    else: sa=1.0 if not page else 0.5
    kt={c.at[v,"table_id"] for v in kmeas}; pt={c.at[v,"table_id"] for v in pmeas}
    st=len(kt&pt)/len(kt|pt) if kt|pt else 1.0
    sv=len(set(kmeas)&set(pmeas))/len(set(kmeas)|set(pmeas)) if set(kmeas)|set(pmeas) else 1.0
    return 0.25*sa+0.5*st+0.25*sv, dict(age=sa,tables=round(st,2),vars=round(sv,2))
if __name__=="__main__":
    data,keyf,outf=sys.argv[1:4]
    cats=load_cats(f"{data}/catalogs"); key=json.load(open(keyf))["units"]
    sub={(m["concept"],m["cohort"]):[str(v).split(".")[0] for v in m.get("variables",[])] for m in json.load(open(outf))["mappings"]}
    tot=[];old=[]
    for k in key:
        s,d=score_unit(cats[k["study"]],k["variables"],sub.get((k["concept"],k["study"]),[]))
        p=set(sub.get((k["concept"],k["study"]),[])); t=set(k["variables"]); old.append(len(p&t)/len(p|t) if p|t else 1)
        tot.append(s)
        if len(sys.argv)>4: print(f'{k["concept"]:28s} {k["study"]:7s} {s:.2f} {d}')
    print(f"ROLE-BASED REWARD {sum(tot)/len(tot):.3f}   (strict Jaccard {sum(old)/len(old):.3f})")
