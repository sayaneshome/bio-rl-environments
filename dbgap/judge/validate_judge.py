"""Locked validation probes for the LLM judge (known correct verdicts), run twice for repeatability."""
import json, random, sys, os, collections, math, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); import llm_judge as J
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = f"{B}/environments/dbgap_harmonization_29cohorts"
cats = J.load_cats(f"{E}/environment/data/catalogs"); key = json.load(open(f"{E}/tests/hidden/key.json"))["units"]
defs = {d["concept"]: d for d in json.load(open(f"{E}/environment/data/target_concepts.json"))}
R = ("measurement", "modifier", "selector", "age")
items_of = lambda k: [(v, r) for r in R for v in k[r]]
rng = random.Random(2026); probes = []
def add(kind, k, cand, cand_const, ok):
    probes.append({"pid": f"{kind}:{k['concept']}|{k['study']}", "kind": kind, "cohort": k["study"], "def": defs[k["concept"]],
                   "ref": items_of(k), "ref_const": k["constant"], "cand": cand, "cand_const": cand_const, "cat": cats[k["study"]], "ok": ok})
nonconst = [k for k in key if not k["constant"] and k["measurement"]]
for k in rng.sample(key, 12): add("identical", k, items_of(k), k["constant"], {"EQUIVALENT"})
# duplicate-table copies: same variable_name and n (within 1%) in a different table of the same cohort
dup = []
for k in nonconst:
    c = cats[k["study"]]; sub = []
    for v, r in items_of(k):
        x = c.loc[v]; m = c[(c.variable_name == x.variable_name) & (c.table_id != x.table_id)]
        if pd.notna(x.n): m = m[(m.n - x.n).abs() <= 0.01 * x.n]
        sub.append((m.index[0], r) if len(m) and r == "measurement" else (v, r))
    if sub != items_of(k): dup.append((k, sub))
for k, sub in rng.sample(dup, min(10, len(dup))): add("duplicate_copy", k, sub, False, {"EQUIVALENT"})
bycoh = collections.defaultdict(list)
for k in nonconst: bycoh[k["study"]].append(k)
sw = [k for k in nonconst if len(bycoh[k["study"]]) > 1]
for k in rng.sample(sw, 12):
    other = rng.choice([o for o in bycoh[k["study"]] if o["concept"].split("_")[0] != k["concept"].split("_")[0]] or [o for o in bycoh[k["study"]] if o is not k])
    add("wrong_phenotype", k, items_of(other), False, {"NOT_EQUIVALENT"})
ag = [k for k in nonconst if k["age"]]
for k in rng.sample(ag, 8): add("age_only", k, [(v, "age") for v in k["age"]], False, {"NOT_EQUIVALENT"})
sp = [k for k in nonconst if k["modifier"] or k["selector"]]
for k in rng.sample(sp, min(8, len(sp))): add("cleaning_dropped", k, [(v, r) for v, r in items_of(k) if r in ("measurement", "age")], False, {"MINOR_DIFFERENCE", "NOT_EQUIVALENT"})
print(len(probes), "probes:", dict(collections.Counter(p["kind"] for p in probes)), flush=True)
runs = []
for rep in (1, 2):
    random.seed(rep)
    for p in probes: p["pid"] = p["pid"].split("#")[0] + f"#r{rep}"
    runs.append(J.judge_items(probes, f"{B}/judge/logs/validation_r{rep}"))
rows = []
for p in probes:
    base = p["pid"].split("#")[0]; l1 = runs[0][base + "#r1"]["label"]; l2 = runs[1][base + "#r2"]["label"]
    rows.append({"probe": base, "kind": p["kind"], "expected": "/".join(sorted(p["ok"])), "rep1": l1, "rep2": l2,
                 "correct_rep1": l1 in p["ok"], "abstain_rep1": l1 in ("needs_review", "grader_error"),
                 "false_pass_rep1": l1 == "EQUIVALENT" and "EQUIVALENT" not in p["ok"],
                 "false_fail_rep1": l1 == "NOT_EQUIVALENT" and "EQUIVALENT" in p["ok"]})
df = pd.DataFrame(rows); os.makedirs(f"{B}/judge/results", exist_ok=True); df.to_csv(f"{B}/judge/results/validation_probes.csv", index=False)
neg = df[~df.expected.str.contains("^EQUIVALENT$")]
flips = sum(1 for r in (runs[0], runs[1]) for v in r.values() if v["label"] == "needs_review" and v.get("o1") and v.get("o2") and v["o1"]["label"] != v["o2"]["label"])
summ = {"rubric": J.RUBRIC_VERSION, "judge_model": J.JUDGE_MODEL, "probes": len(df),
        "accuracy_rep1": round(df.correct_rep1.mean(), 3), "abstention_rate_rep1": round(df.abstain_rep1.mean(), 3),
        "false_pass": f"{int(neg.false_pass_rep1.sum())}/{len(neg)}", "false_pass_upper95_rule_of_three": round(3/len(neg), 3) if neg.false_pass_rep1.sum()==0 else None,
        "false_fail": f"{int(df.false_fail_rep1.sum())}/{int((~df.index.isin(neg.index)).sum())}",
        "order_flip_rate": round(flips / (2 * len(df)), 3), "repeat_agreement": round((df.rep1 == df.rep2).mean(), 3),
        "by_kind": df.groupby("kind").correct_rep1.mean().round(2).to_dict(),
        "confusion_rep1": pd.crosstab(df.kind, df.rep1).to_dict()}
json.dump(summ, open(f"{B}/judge/results/validation_summary.json", "w"), indent=1); print(json.dumps(summ, indent=1))
