"""Shared vocabulary logic: load the concept universe + ancestry and expand a concept set expression."""
import pandas as pd, collections, pathlib
def load(data_dir):
    d = pathlib.Path(data_dir)
    con = pd.read_csv(d / "vocab_concepts.tsv.gz", sep="\t", low_memory=False)
    up = collections.defaultdict(set)
    if not (d / "vocab_ancestry.tsv.gz").exists(): return con, up      # episode without hierarchy
    anc = pd.read_csv(d / "vocab_ancestry.tsv.gz", sep="\t")
    for a, b in zip(anc.descendant_id.values, anc.ancestor_id.values): up[int(a)].add(int(b))
    return con, up
def expand(items, universe, up):
    """Concepts in the universe selected by the expression: included (itself, or a descendant of an
    includeDescendants item) minus excluded (same rule)."""
    def sel(flagged):
        ids = {int(i["concept_id"]) for i in flagged}; desc = {int(i["concept_id"]) for i in flagged if i.get("includeDescendants", True)}
        return {u for u in universe if u in ids or (up.get(u, set()) & desc)}
    inc = [i for i in items if not i.get("isExcluded")]; exc = [i for i in items if i.get("isExcluded")]
    return sel(inc) - (sel(exc) if exc else set())
