"""Parse dbGaP public data_dict + var_report XMLs into a variable catalog."""
import xml.etree.ElementTree as ET, glob, os, sys, pandas as pd, re
def parse_dir(d):
    rows=[]; vr={}
    for f in glob.glob(f"{d}/*var_report.xml"):
        try: root=ET.parse(f).getroot()
        except ET.ParseError: continue
        for v in root.iter("variable"):
            vid=v.get("id")
            if re.search(r"\.c\d+$",vid): continue
            phv=vid.split(".")[0]; st=v.find("total/stats/stat"); s={}
            if st is not None: s={k:st.get(k) for k in ("n","nulls","mean","sd","median","min","max")}
            en=v.findall("total/stats/enum")
            if en: s["value_counts"]="; ".join(f'{e.get("code")}={e.get("count")}' for e in en[:15])
            vr[phv]=s
    for f in glob.glob(f"{d}/*data_dict.xml"):
        try: root=ET.parse(f).getroot()
        except ET.ParseError: continue
        pht=root.get("id"); study=root.get("study_id"); tdesc=(root.findtext("description") or "").strip()
        tname=re.sub(r"^.*?pht\d+\.v\d+\.(p\d+\.)?","",os.path.basename(f)).replace(".data_dict.xml","")
        for v in root.iter("variable"):
            phv=v.get("id").split(".")[0]
            vals="; ".join(f'{x.get("code")}={(x.text or "").strip()}' for x in v.findall("value"))
            r=dict(study=study,table_id=pht.split(".")[0],table_name=tname,table_description=tdesc,
                   variable_id=phv,variable_name=v.findtext("name"),description=(v.findtext("description") or "").strip(),
                   type=v.findtext("type"),units=v.findtext("unit"),coded_values=vals[:1500],comment=(v.findtext("comment") or "").strip()[:500])
            r.update({k:vr.get(phv,{}).get(k) for k in ("n","nulls","mean","sd","median","min","max","value_counts")})
            rows.append(r)
    return pd.DataFrame(rows)
if __name__=="__main__":
    df=parse_dir(sys.argv[1]); print(df.shape); print(df.head(3).T)
