import os
import json,pandas as pd,re,sys
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
D=sys.argv[1]; defs=json.load(open(f"{D}/target_concepts.json")); out=[]
import glob,os
for s in [os.path.basename(f).replace("_variables.tsv.gz","") for f in glob.glob(f"{D}/catalogs/*")]:
    c=pd.read_csv(f"{D}/catalogs/{s}_variables.tsv.gz",sep="\t",low_memory=False).fillna("")
    txt=(c.variable_name+" "+c.description+" "+c.table_description.str[:200]).values
    vec=TfidfVectorizer(stop_words="english").fit(txt); X=vec.transform(txt)
    agei=linear_kernel(vec.transform(["age at baseline exam visit 1"]),X).ravel().argmax()
    for d in defs:
        if s not in d["cohorts_to_map"]: continue
        sc=linear_kernel(vec.transform([d["concept"].replace("_"," ")+" "+d["description"]]),X).ravel()
        v=[c.variable_id[sc.argmax()]]+([c.variable_id[agei]] if d["requires_age_at_measurement"] else [])
        out.append({"concept":d["concept"],"cohort":s,"variables":[{"id":x,"role":"age" if i else "measurement"} for i,x in enumerate(v)]})
json.dump({"mappings":out},open(sys.argv[2],"w"))
