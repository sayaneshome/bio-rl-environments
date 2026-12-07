"""Offline OMOP vocabulary browser (a subset of the OHDSI standard vocabularies with its hierarchy).

  python vocab.py search "heart failure" [--domain Condition] [--all]   # regex on names; standard concepts by default
  python vocab.py show 316139
  python vocab.py parents 316139 | children 316139 | ancestors 316139 | descendants 316139 [--limit 50]
  python vocab.py expand output/answer.json        # what your concept set expression selects

record_count = number of records with that concept across the OHDSI network (a rough measure of how common it is)."""
import sys, json, argparse, vocab_lib
con, up = vocab_lib.load("data"); con = con.set_index("concept_id", drop=False)
down = {}
for d, ancs in up.items():
    for a in ancs: down.setdefault(a, set()).add(d)
def direct_parents(c):
    a = up.get(c, set()); return {p for p in a if not any(p in up.get(q, set()) for q in a if q != p)}
def direct_children(c):
    return {d for d in down.get(c, set()) if c in direct_parents(d)}
def table(ids, limit):
    ids = [i for i in ids if i in con.index]
    t = con.loc[ids].sort_values("record_count", ascending=False)
    print(f"{len(t)} concepts"); print(t[["concept_id", "concept_name", "domain_id", "vocabulary_id", "concept_class_id", "standard_concept", "record_count"]].head(limit).to_string(index=False))
ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("arg"); ap.add_argument("--domain", default=""); ap.add_argument("--all", action="store_true"); ap.add_argument("--limit", type=int, default=40)
a = ap.parse_args()
import os
if a.cmd in ("parents", "children", "ancestors", "descendants", "expand") and not os.path.exists("data/vocab_ancestry.tsv.gz"):
    sys.exit("No hierarchy is available in this episode; decide includeDescendants from your knowledge of the vocabulary.")
if a.cmd == "search":
    m = con[con.concept_name.str.contains(a.arg, case=False, regex=True, na=False)]
    if not a.all: m = m[m.standard_concept == "S"]
    if a.domain: m = m[m.domain_id == a.domain]
    table(list(m.concept_id), a.limit)
elif a.cmd == "show":
    c = int(a.arg); print(con.loc[c].to_string()); print("parents:", sorted(direct_parents(c))[:20], "| n descendants:", len(down.get(c, ())))
elif a.cmd in ("parents", "children", "ancestors", "descendants"):
    c = int(a.arg); f = {"parents": direct_parents, "children": direct_children, "ancestors": lambda x: up.get(x, set()), "descendants": lambda x: down.get(x, set())}[a.cmd]
    table(list(f(c)), a.limit)
elif a.cmd == "expand":
    items = json.load(open(a.arg))["items"]; got = vocab_lib.expand(items, set(con.index), up); table(list(got), a.limit)
