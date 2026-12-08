"""Build expert-review packets for the dbGaP harmonization environment (rl/review/).

  python rl/builders/build_dbgap_review.py

1. dbgap_adjudication_54.xlsx: the 54 phenotype-cohort pairs Opus failed twice in the 8-cohort benchmark
   (~/Desktop/Mextropic_dbGaP_RL_Envs/hard_subset_adjudication.xlsx, or BIO_RL_ADJUDICATION), refreshed to episode IDs:
   current curator key with roles, whether the key changed, the old Opus attempts re-scored with the current
   (equivalence-aware) grader, and alternatives the grader already accepts. Verdict dropdown as before.
2. dbgap_blinded_review.xlsx: episodes that both Opus and Haiku missed (reward < 0.9) in the calibration run. The raw
   model answers were not kept, so this is a variable-level blinded review: the curator's variables are shuffled
   together with their closest catalog look-alikes, and the reviewer marks each REQUIRED / ACCEPTABLE ALTERNATIVE /
   NOT NEEDED without knowing which are the curator's. The unblinding map is written to keys/ (private).

Both packets reveal curator variables, including test-split keys: keep rl/review/ private.
"""
import json, os, random, re, sys, pathlib
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
RL = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RL)); from common.env import Env
OUT = RL / "review"; OUT.mkdir(exist_ok=True)
ADJ = os.environ.get("BIO_RL_ADJUDICATION", os.path.expanduser("~/Desktop/Mextropic_dbGaP_RL_Envs/hard_subset_adjudication.xlsx"))
env = Env("dbgap_harmonization"); E = env.mod
EPS = {e["episode_id"]: e for s in ("train", "test") for e in env.episodes(s)}
defs = json.load(open(RL / "dbgap_harmonization/data/concepts.json"))

def vline(c, v, role=None):
    if v not in c.index: return f"{v} (not in catalog)"
    x = c.loc[v]; n = "" if pd.isna(x.n) else f" | n={int(x.n)}"
    return f"{v} | {'' if role is None else role + ' | '}{x.table_name} | {x.variable_name}{n} | {str(x.description)[:90]}"

def write_sheet(ws, df, widths, verdict_col=None, options=None, extra_dv=None):
    ws.append(list(df.columns))
    for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="305496"); c.alignment = Alignment(wrap_text=True, vertical="top")
    for row in df.itertuples(index=False): ws.append([("" if (isinstance(v, float) and v != v) else v) for v in row])
    for i, w in enumerate(widths, 1): ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for r in ws.iter_rows(min_row=2):
        for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    for col, opts in ([(verdict_col, options)] if verdict_col else []) + (extra_dv or []):
        L = ws.cell(1, list(df.columns).index(col) + 1).column_letter
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"{L}2:{L}{len(df) + 1}")

# ---------------- 1. 54-pair adjudication ----------------
old = pd.read_excel(ADJ, sheet_name="Adjudicate")
rows = []
for r in old.itertuples():
    eid = f"dbgap-{r.concept}-{r.cohort}"; ep = EPS[eid]; k = env.key(ep); c = E.catalog(ep["cohort"])
    oldkey = set(re.findall(r"phv\d+", str(r.expert_key_variables))); newkey = {v for role in E.ROLES for v in k[role]}
    def rescore(txt):
        ids = re.findall(r"phv\d+", str(txt))
        var = [{"id": v, "role": "age" if v in c.index and re.search(r"\bage", str(c.at[v, "variable_name"]).lower() + " " + str(c.at[v, "description"]).lower()) else "measurement"} for v in ids]
        s = env.score(ep, answer={"variables": var}); return round(s["reward"], 3), round(s["reward_strict"], 3)
    a1, a2 = rescore(r.opus_attempt1_variables), rescore(r.opus_attempt2_variables)
    alts = [f"{v} -> {', '.join(xs)}" for v, xs in (k.get("alternatives") or {}).items()] + \
           [f"average {', '.join(g['averages'])} <-> readings {', '.join(g['readings'])}" for g in k.get("average_groups") or []]
    rows.append({"episode_id": eid, "split": ep["split"], "difficulty": ep.get("difficulty"), "concept": r.concept, "cohort": r.cohort,
                 "phenotype_description": defs[r.concept].get("description", "")[:300], "auto_hint": r.auto_hint,
                 "verdict": "", "notes": "",
                 "curator_key_now (role-labelled)": "\n".join(vline(c, v, role) for role in E.ROLES for v in k[role]) + ("\n(constant by design)" if k["constant"] else ""),
                 "key_changed_since_8cohort_version": "yes" if oldkey != newkey else "no",
                 "opus_attempt1_variables": r.opus_attempt1_variables, "opus_attempt2_variables": r.opus_attempt2_variables,
                 "attempt1_reward_now (equiv / strict)": f"{a1[0]} / {a1[1]}", "attempt2_reward_now (equiv / strict)": f"{a2[0]} / {a2[1]}",
                 "alternatives_grader_already_accepts": "\n".join(alts)})
A = pd.DataFrame(rows)
wb = Workbook(); ws = wb.active; ws.title = "How to use"
for line in ["Each row is a phenotype-cohort pair that Opus failed in both blind attempts of the 8-cohort benchmark (role-based score < 0.5).",
             "Now mapped to the RL episode IDs and re-scored with the current grader, which already accepts identical copies and study averages (column O).",
             "Compare the curator key (column J, with roles) with Opus's attempts (L, M). Pick a verdict in column H:",
             "GENUINE: Opus's choice would give a wrong or clearly inferior phenotype.",
             "EQUIVALENT: Opus's choice would give the same phenotype values (copy in another table, precomputed summary). These become accepted alternatives.",
             "DEBATABLE: both are defensible definitions.   KEY ERROR: the curator's set looks wrong or incomplete (say what in notes).",
             "Opus attempts were stored without roles; for re-scoring, age-like variables were labelled age and the rest measurement.",
             "PRIVATE: contains curator answers, including test-split keys. Do not share outside the review team."]:
    ws.append([line])
ws.column_dimensions["A"].width = 150
write_sheet(wb.create_sheet("Adjudicate"), A, [34, 7, 9, 26, 10, 50, 28, 14, 30, 80, 12, 60, 60, 14, 14, 50], "verdict", ["GENUINE", "EQUIVALENT", "DEBATABLE", "KEY ERROR"])
wb.save(OUT / "dbgap_adjudication_54.xlsx")
print(f"adjudication: {len(A)} pairs | key changed: {(A.key_changed_since_8cohort_version == 'yes').sum()} | split {A.split.value_counts().to_dict()}")

# ---------------- 2. blinded variable-level review ----------------
runs = pd.concat([pd.read_csv(f) for f in sorted((RL / "results").glob("runs_dbgap_harmonization_*.csv")) if "variants" not in f.name])
base = runs[runs.split == "test"]
piv = base.pivot_table(index="episode_id", columns="model", values="reward", aggfunc="mean")
both = piv[(piv.get("opus", 1) < 0.9) & (piv.get("haiku", 1) < 0.9)].index.tolist()
rng = random.Random(2026); items = []; unblind = []; epsum = []
for eid in both:
    ep = EPS[eid]; k = env.key(ep); c = E.catalog(ep["cohort"]).copy()
    keyvars = [(v, r) for r in E.ROLES for v in k[r] if v in c.index]
    cat = c.reset_index(); txt = (cat.variable_name.astype(str) + " " + cat.description.astype(str) + " " + cat.table_name.astype(str)).values
    vec = TfidfVectorizer(stop_words="english").fit(txt); X = vec.transform(txt); kv = {v for v, _ in keyvars}; decoys = []
    for v, _ in keyvars:                                   # 3 nearest look-alikes per curator variable
        i = cat.index[cat.variable_id == v][0]; sim = linear_kernel(X[i], X).ravel(); added = 0
        for j in sim.argsort()[::-1]:
            x = cat.variable_id[j]
            if x not in kv and x not in decoys: decoys.append(x); added += 1
            if added == 3: break
    alts = {x for xs in (k.get("alternatives") or {}).values() for x in xs} | {x for g in k.get("average_groups") or [] for x in g["averages"] + g["readings"]}
    listed = list(kv) + [d for d in decoys[: max(4, 15 - len(kv))]] + [a for a in alts if a not in kv and a not in decoys]
    rng.shuffle(listed)
    d = defs[ep["concept"]]
    parts = {m: base[(base.episode_id == eid) & (base.model == m)].parts.tolist() for m in ("opus", "haiku")}
    epsum.append({"episode_id": eid, "cohort": ep["cohort"], "phenotype": ep["concept"], "phenotype_description": d.get("description", "")[:400],
                  "units / codes": f"{d.get('units', '')} {d.get('encoded_values', '')}".strip(), "n_variables_listed": len(listed),
                  "model_scores (opus / haiku)": f"{piv.at[eid, 'opus']:.2f} / {piv.at[eid, 'haiku']:.2f}",
                  "score parts (opus | haiku)": f"{parts['opus']} | {parts['haiku']}",
                  "is_phenotype_derivable_from_listed (verdict)": "", "notes": ""})
    for i, x in enumerate(listed, 1):
        r = c.loc[x]; f = lambda col: "" if pd.isna(r.get(col)) else str(r.get(col))[:120]
        items.append({"episode_id": eid, "item": i, "variable_id": x, "table": f("table_name"), "name": f("variable_name"), "description": f("description"),
                      "type": f("type"), "units": f("units"), "codes": f("coded_values"), "n": f("n"), "mean": f("mean"), "value_counts": f("value_counts"),
                      "verdict": "", "role_if_required": "", "notes": ""})
        unblind.append({"episode_id": eid, "item": i, "variable_id": x, "curator_role": dict((v, r) for v, r in keyvars).get(x, ""),
                        "source": "curator" if x in kv else ("grader_alternative" if x in alts else "look_alike")})
wb = Workbook(); ws = wb.active; ws.title = "How to use"
for line in ["Blinded review of episodes that both Claude Opus and Claude Haiku missed (reward < 0.9) in the calibration run.",
             "For each phenotype (sheet Episodes), the Variables sheet lists candidate variables from that cohort's public catalog in random order.",
             "Some are the expert curator's choice, others are look-alikes; which is which is hidden.",
             "Mark each variable: REQUIRED (needed to derive the phenotype), ACCEPTABLE ALTERNATIVE (could replace a required one with the same values),",
             "NOT NEEDED, or CANNOT TELL. For REQUIRED variables give a role: measurement, modifier (corrects/recodes), selector (picks records/visits), age.",
             "Then answer, per episode, whether the phenotype can be derived from the listed variables (YES / PARTLY / NO).",
             "The raw model answers from the calibration run were not kept, so models' choices are not shown; scores and score parts are.",
             "PRIVATE: contains curator variables, including test-split episodes."]:
    ws.append([line])
ws.column_dimensions["A"].width = 150
write_sheet(wb.create_sheet("Episodes"), pd.DataFrame(epsum), [36, 10, 26, 60, 24, 10, 16, 60, 20, 30], "is_phenotype_derivable_from_listed (verdict)", ["YES", "PARTLY", "NO"])
write_sheet(wb.create_sheet("Variables"), pd.DataFrame(items), [36, 6, 13, 26, 16, 60, 9, 9, 30, 9, 9, 30, 22, 16, 30],
            "verdict", ["REQUIRED", "ACCEPTABLE ALTERNATIVE", "NOT NEEDED", "CANNOT TELL"],
            [("role_if_required", ["measurement", "modifier", "selector", "age"])])
wb.save(OUT / "dbgap_blinded_review.xlsx")
U = pd.DataFrame(unblind); U.to_csv(RL / "dbgap_harmonization/keys/blinded_review_unblind.csv", index=False)
print(f"blinded review: {len(both)} episodes, {len(items)} variables ({U.source.value_counts().to_dict()}); unblinding map in keys/")
