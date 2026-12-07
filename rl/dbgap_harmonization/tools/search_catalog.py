"""Search this cohort's dbGaP variable catalog.
Usage: python search_catalog.py "<regex>" [--table <text>] [--limit 40] [--show phv00000001]
Matches the regex (case-insensitive) against variable name, description and table name."""
import sys,glob,argparse,pandas as pd
ap=argparse.ArgumentParser(); ap.add_argument("pattern",nargs="?",default=""); ap.add_argument("--table",default=""); ap.add_argument("--limit",type=int,default=40); ap.add_argument("--show",default="")
a=ap.parse_args(); c=pd.read_csv(glob.glob("data/*_variables.tsv.gz")[0],sep="\t",low_memory=False).fillna("")
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",90)
if a.show:
    r=c[c.variable_id.str.startswith(a.show)]
    for _,x in r.iterrows(): print("\n".join(f"{k}: {v}" for k,v in x.items() if str(v)!="")); print("---")
    sys.exit()
txt=c.variable_name+" | "+c.description+" | "+c.table_name+" "+c.table_description.str[:120]
m=c[txt.str.contains(a.pattern,case=False,regex=True)]
if a.table: m=m[(m.table_name+" "+m.table_description).str.contains(a.table,case=False)]
print(f"{len(m)} matches"); print(m[["variable_id","table_name","variable_name","description","n"]].head(a.limit).to_string(index=False))
