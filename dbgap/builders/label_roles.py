"""Label each curator variable's role by reading the TOPMed DCC harmonization R code (claude -p, batched, parallel)."""
import json,sys,os,subprocess,concurrent.futures as cf,re
units=json.load(open(sys.argv[1])); OUT=sys.argv[2]; B=12
done=json.load(open(OUT)) if os.path.exists(OUT) else {}
PROMPT="""You are reading R harmonization functions written by the TOPMed Data Coordinating Center. For each unit below, assign every listed study variable exactly one role, based ONLY on how the R code uses it:
- "age": age at measurement.
- "measurement": its values determine the harmonized phenotype value (directly, by arithmetic, by recoding, or as a gating question whose answer sets the value, e.g. 'ever smoked = no' -> current smoker 0).
- "modifier": changes or screens values without supplying them (correction terms such as random-zero readings, unit conversion, plausibility checks like SBP>=DBP, fasting or medication filters that set values to NA, exclusion flags).
- "selector": picks which records, cohort, visit or exam are used (cohort identifiers, visit type, days since enrollment, exam number), without entering the value.
Also set "constant": true if the code assigns the phenotype a constant for everyone (e.g. mi_prior = "0") rather than from data.
Return ONLY JSON: {"<unit_id>": {"roles": {"<phv>": "<role>", ...}, "constant": false}, ...}

UNITS:
"""
def run(batch):
    txt=PROMPT+json.dumps(batch,indent=1)
    for attempt in range(3):
        p=subprocess.run(["claude","-p","--model","opus","--output-format","text"],input=txt,capture_output=True,text=True,timeout=900)
        m=re.search(r"\{.*\}",p.stdout,re.S)
        try:
            d=json.loads(m.group(0)); return d
        except Exception: continue
    return {}
todo=[u for u in units if u["unit_id"] not in done]
batches=[todo[i:i+B] for i in range(0,len(todo),B)]
with cf.ThreadPoolExecutor(6) as ex:
    for d in ex.map(run,batches):
        done.update(d); json.dump(done,open(OUT,"w"),indent=1); print(len(done),"/",len(units),flush=True)
