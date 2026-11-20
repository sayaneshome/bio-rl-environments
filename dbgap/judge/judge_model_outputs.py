"""Shadow-mode judging of model outputs on v3. Exact matches are EQUIVALENT by code; all other pairs go to the judge.
Reports, per model: code reward, judge label mix, and pair pass rates under code-only vs code-or-judge rules."""
import json, sys, os, collections, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); import llm_judge as J
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = f"{B}/environments/dbgap_harmonization_29cohorts"
sys.path.insert(0, f"{B}/builders"); from grade3 import evaluate
cats = J.load_cats(f"{E}/environment/data/catalogs"); key = json.load(open(f"{E}/tests/hidden/key.json"))["units"]
defs = {d["concept"]: d for d in json.load(open(f"{E}/environment/data/target_concepts.json"))}
R = ("measurement", "modifier", "selector", "age")
models = sys.argv[1:] or ["opus", "fable", "sonnet", "haiku"]
summary = []; allrows = []
for m in models:
    f = f"{B}/results/model_outputs/{m}.json"
    code = evaluate(f"{E}/environment/data", f"{E}/tests/hidden/key.json", f).set_index(["concept", "cohort"])
    sub = {(x["concept"], x["cohort"]): x for x in json.load(open(f))["mappings"]}
    items = []
    for k in key:
        s = sub.get((k["concept"], k["study"]), {})
        cand = [(str(v.get("id", "")).split(".")[0], v.get("role", "measurement")) for v in s.get("variables", [])]
        ref = [(v, r) for r in R for v in k[r]]
        if code.loc[(k["concept"], k["study"]), "score"] >= 0.999: continue
        items.append({"pid": f"{m}:{k['concept']}|{k['study']}", "cohort": k["study"], "def": defs[k["concept"]], "ref": ref,
                      "ref_const": k["constant"], "cand": cand, "cand_const": bool(s.get("constant")), "cat": cats[k["study"]]})
    print(m, "pairs sent to judge:", len(items), flush=True)
    v = J.judge_items(items, f"{B}/judge/logs/outputs_{m}")
    rows = []
    for k in key:
        cs = code.loc[(k["concept"], k["study"]), "score"]; pid = f"{m}:{k['concept']}|{k['study']}"
        lab = "EQUIVALENT (exact)" if cs >= 0.999 else v[pid]["label"]
        rows.append({"model": m, "concept": k["concept"], "cohort": k["study"], "code_score": round(cs, 3), "judge": lab,
                     "reason": "" if cs >= 0.999 else (v[pid].get("o1") or {}).get("reason", "")})
    df = pd.DataFrame(rows); allrows.append(df)
    lab = df.judge.str.replace(" (exact)", "", regex=False)
    hybrid = df.apply(lambda r: max(r.code_score, J.CREDIT.get(r.judge.replace(" (exact)", ""), r.code_score)), axis=1)
    summary.append({"model": m, "code_reward": round(df.code_score.mean(), 3), "hybrid_reward": round(hybrid.mean(), 3),
                    "pairs_pass_code(>=0.7)": int((df.code_score >= 0.7).sum()),
                    "pairs_pass_code_or_judge_equivalent": int(((df.code_score >= 0.7) | (lab == "EQUIVALENT")).sum()),
                    **{f"judge_{l}": int((lab == l).sum()) for l in ("EQUIVALENT", "MINOR_DIFFERENCE", "NOT_EQUIVALENT", "needs_review", "grader_error")}})
    print(summary[-1], flush=True)
pd.concat(allrows).to_csv(f"{B}/judge/results/judge_verdicts_v3.csv", index=False)
pd.DataFrame(summary).to_csv(f"{B}/judge/results/judge_summary_v3.csv", index=False)
print(pd.DataFrame(summary).to_string())
