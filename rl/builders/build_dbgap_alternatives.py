"""Add accepted alternatives to the dbGaP harmonization keys (equivalence-aware reward).

True outcome scoring (running each harmonization on participant data) is impossible on the public tier: only data
dictionaries and aggregate variable summaries are open. This script adds the closest honest substitute: variables
that the public summaries show to be the *same data* as a curator variable. It is deliberately conservative; anything
it cannot show from summaries is left to the LLM judge (episode.judge) or to expert review (rl/review/).

Rules (all within one cohort's catalog):
  R1  Copy (any role). Candidate x is accepted for curator variable v when ALL hold:
      - same `type`, and n >= 50;
      - IDENTICAL summaries: same n and nulls, and either identical value_counts or identical mean, sd, median, min
        and max (variables with neither value_counts nor mean never get copies);
      - same variable name (case-insensitive), or same description, or description word overlap (Jaccard over words
        of >= 3 letters) >= 0.5;
      - the descriptions carry the same "discriminating" tokens: numbers, ordinals (1st/second/...), left/right,
        and exam/visit/year numbers (so 2nd vs 3rd reading, left vs right, Exam 4 vs Exam 5 are never copies).
  R2  Readings <-> study average (measurement only). If the curator used >= 2 readings from one table (descriptions
      mention 1st/2nd/3rd/first/second/third/reading/examiner), a variable described as an average/mean/avg is accepted
      in their place when it shares a measurement word (>= 5 letters, e.g. "systolic") with the readings, its n is
      within 2% of the readings' smallest n, and its mean is within 0.25% of the mean of the readings' means. When the
      curator also used random-zero "zero readings" from that table, the target is the NET mean (raw minus zero), as
      in ARIC/CARDIA random-zero sphygmomanometry.
      The reverse is also accepted: when the curator used one average variable, a set of 2-3 readings from one table
      meeting the same conditions is accepted in its place.

Output: each key gains "alternatives" {curator_var: [accepted vars]} and "average_groups"
[{"readings": [...], "averages": [...], "key_side": "readings"|"averages"}]. Keys stay private (keys/ is gitignored).
A per-rule listing for expert spot-checks goes to keys/alternatives_listing.csv.

  python rl/builders/build_dbgap_alternatives.py
"""
import json, re, itertools, pathlib, sys
import pandas as pd
RL = pathlib.Path(__file__).resolve().parent.parent
E = RL / "dbgap_harmonization"
ROLES = ("measurement", "modifier", "selector", "age")
READING = re.compile(r"\b(1st|2nd|3rd|first|second|third|reading|examiner)\b", re.I)
ZERO = re.compile(r"\bzero\b", re.I)
AVERAGE = re.compile(r"\b(average|mean|avg|ave)\b", re.I)
STOP = {"the", "and", "for", "with", "from", "was", "were", "this", "that", "blood", "pressure", "reading", "first", "second",
        "third", "examiner", "average", "mean", "visit", "exam", "baseline"}

def words(s, minlen=3):
    return {w for w in re.findall(r"[a-z]+", str(s).lower()) if len(w) >= minlen and w not in {"the", "and", "for", "with", "from"}}

def vc(s):
    """'0=13469; 1=1471' -> {'0': proportion, ...} or None."""
    if not isinstance(s, str) or "=" not in s: return None
    d = {}
    for part in s.split(";"):
        if "=" not in part: continue
        k, v = part.rsplit("=", 1)
        try: d[k.strip()] = float(v)
        except ValueError: return None
    t = sum(d.values())
    return {k: v / t for k, v in d.items()} if t > 0 and len(d) >= 2 else None

def num(x):
    try:
        f = float(x); return None if f != f else f
    except (TypeError, ValueError): return None

def _r(x):
    f = num(x); return None if f is None else float(f"{f:.6g}")

def same_stats(a, b):
    na, nb = num(a.n), num(b.n)
    if na is None or na < 50 or na != nb or _r(a.nulls) != _r(b.nulls) or str(a.type) != str(b.type): return False
    if vc(a.value_counts) or vc(b.value_counts):
        return isinstance(a.value_counts, str) and isinstance(b.value_counts, str) and \
               sorted(p.strip() for p in a.value_counts.split(";")) == sorted(p.strip() for p in b.value_counts.split(";"))
    if num(a["mean"]) is None: return False
    return all(_r(a[k]) == _r(b[k]) for k in ("mean", "sd", "median", "min", "max"))

DISC = re.compile(r"\b(\d+|1st|2nd|3rd|\d+th|first|second|third|fourth|fifth|left|right|upper|lower|exam\s*\d+|visit\s*\d+|year\s*\d+)\b", re.I)
def disc(s): return sorted(m.lower().replace(" ", "") for m in DISC.findall(str(s)))

def similar_text(a, b):
    if disc(a.description) != disc(b.description): return False
    if str(a.variable_name).strip().lower() == str(b.variable_name).strip().lower(): return True
    if str(a.description).strip().lower() == str(b.description).strip().lower(): return True
    wa, wb = words(a.description), words(b.description)
    return bool(wa | wb) and len(wa & wb) / len(wa | wb) >= 0.5

def measure_words(s):
    return {w for w in words(s, 5) if w not in STOP}

def build():
    keys = {s: json.load(open(E / f"keys/{s}_keys.json")) for s in ("train", "test")}
    eps = {json.loads(l)["episode_id"]: json.loads(l) for s in ("train", "test") for l in open(E / f"episodes/{s}.jsonl")}
    cats, listing = {}, []
    for split, kk in keys.items():
        for eid, k in kk.items():
            co = eps[eid]["cohort"]
            if co not in cats: cats[co] = pd.read_csv(E / f"data/catalogs/{co}_variables.tsv.gz", sep="\t", low_memory=False).set_index("variable_id")
            c = cats[co]; alts = {}
            # R1 copies, any role
            for v in {x for r in ROLES for x in k[r]}:
                if v not in c.index: continue
                a = c.loc[v]; nv = num(a.n)
                if nv is None or nv < 50: continue
                cand = c[(c.n == nv) & (c.index != v)]
                acc = [x for x, b in cand.iterrows() if same_stats(a, b) and similar_text(a, b)]
                if acc:
                    alts[v] = sorted(acc)
                    listing += [dict(split=split, episode_id=eid, rule="R1_copy", curator_var=v, curator_desc=str(a.description)[:80],
                                     curator_table=a.table_name, alternative=x, alt_desc=str(c.at[x, "description"])[:80], alt_table=c.at[x, "table_name"]) for x in acc]
            # R2 readings <-> average (measurement)
            groups = []
            meas = [v for v in k["measurement"] if v in c.index]
            by_table = {}
            for v in meas: by_table.setdefault(c.at[v, "table_id"], []).append(v)
            def reading_ok(vs):
                return len(vs) >= 2 and all(READING.search(str(c.at[v, "description"])) for v in vs) and all(num(c.at[v, "mean"]) is not None and num(c.at[v, "n"]) for v in vs)
            allkey = [v for r in ROLES for v in k[r] if v in c.index]
            for t, vs0 in by_table.items():                         # key side = readings
                zero = [v for v in allkey if c.at[v, "table_id"] == t and ZERO.search(str(c.at[v, "description"]))]
                vs = [v for v in vs0 if v not in zero]
                if not reading_ok(vs): continue
                mw = set.intersection(*[measure_words(c.at[v, "description"]) for v in vs])
                if not mw: continue
                target = sum(num(c.at[v, "mean"]) for v in vs) / len(vs); nmin = min(num(c.at[v, "n"]) for v in vs)
                zm = [num(c.at[v, "mean"]) for v in zero if num(c.at[v, "mean"]) is not None]
                if zm: target -= sum(zm) / len(zm)
                vs = sorted(vs + zero)
                avg = [x for x, b in c.iterrows() if x not in vs and AVERAGE.search(str(b.description)) and measure_words(b.description) & mw
                       and num(b["mean"]) is not None and num(b.n) and abs(num(b.n) - nmin) <= 0.02 * nmin and abs(num(b["mean"]) - target) <= 0.0025 * abs(target)]
                if avg:
                    groups.append({"readings": sorted(vs), "averages": sorted(avg), "key_side": "readings"})
                    listing += [dict(split=split, episode_id=eid, rule="R2_average_for_readings", curator_var="+".join(sorted(vs)), curator_desc=str(c.at[vs[0], "description"])[:80],
                                     curator_table=c.at[vs[0], "table_name"], alternative=x, alt_desc=str(c.at[x, "description"])[:80], alt_table=c.at[x, "table_name"]) for x in avg]
            for v in meas:                                           # key side = one average
                d = str(c.at[v, "description"])
                if not AVERAGE.search(d) or num(c.at[v, "mean"]) is None or not num(c.at[v, "n"]): continue
                mw = measure_words(d); nv = num(c.at[v, "n"]); mv = num(c.at[v, "mean"])
                if not mw: continue
                pool = c[[bool(READING.search(str(s))) and not ZERO.search(str(s)) and bool(measure_words(s) & mw) for s in c.description]]
                pool = pool[pool["mean"].notna() & (pool.n >= 0.98 * nv) & (pool.n <= 1.02 * nv)]
                for t, g in pool.groupby("table_id"):
                    ids = list(g.index)[:6]
                    for r in (2, 3):
                        for combo in itertools.combinations(ids, r):
                            m = sum(num(c.at[x, "mean"]) for x in combo) / r
                            if abs(m - mv) <= 0.0025 * abs(mv):
                                groups.append({"readings": sorted(combo), "averages": [v], "key_side": "averages"})
                                listing.append(dict(split=split, episode_id=eid, rule="R2_readings_for_average", curator_var=v, curator_desc=d[:80], curator_table=c.at[v, "table_name"],
                                                    alternative="+".join(sorted(combo)), alt_desc=str(c.at[combo[0], "description"])[:80], alt_table=c.at[combo[0], "table_name"]))
            k["alternatives"] = alts; k["average_groups"] = groups
    for s, kk in keys.items(): json.dump(kk, open(E / f"keys/{s}_keys.json", "w"))
    L = pd.DataFrame(listing); L.to_csv(E / "keys/alternatives_listing.csv", index=False)
    n_eps = len({r["episode_id"] for r in listing})
    print(f"episodes with alternatives: {n_eps} of {sum(len(v) for v in keys.values())}")
    print(L.groupby("rule").agg(rows=("episode_id", "size"), episodes=("episode_id", "nunique")) if len(L) else "none")

if __name__ == "__main__": build()
