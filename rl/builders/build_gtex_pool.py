"""Build the shared GTEx v8 source pool used by the three GTEx RL environments
(gtex_provenance, gtex_confounded_de, gtex_contamination).

Inputs: GTEx v8 open-access files (no dbGaP-controlled data), downloaded from the GTEx Portal
(https://gtexportal.org/home/downloads/adult-gtex/bulk_tissue_expression and .../metadata):
  https://storage.googleapis.com/adult-gtex/bulk-gex/v8/rna-seq/GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_reads.gct.gz
  https://storage.googleapis.com/adult-gtex/annotations/v8/metadata-files/GTEx_Analysis_v8_Annotations_SampleAttributesDS.txt
  https://storage.googleapis.com/adult-gtex/annotations/v8/metadata-files/GTEx_Analysis_v8_Annotations_SubjectPhenotypesDS.txt
Put them in $BIO_RL_RAW/gtex/ (default ~/bio_rl_raw/gtex/), or pass --raw.

Output (rl/gtex_pool/, about 0.65 GB, not in git):
  genes.tsv                        gene_id, gene_symbol (genes expressed in at least one of the 11 tissues)
  counts_<Tissue>.npy              int32 read counts, shape (n_samples, n_genes); rows follow samples.tsv order
  samples.tsv                      one row per library: sample_id, donor, tissue, sex, age, hardy, RIN, ischemic_min,
                                   seq_batch, exonic_rate, row (index into counts_<Tissue>.npy),
                                   opp_sex (pre-existing opposite-sex RNA signal), offtissue (largest off-tissue NNLS
                                   fraction: pre-existing cross-tissue contamination),
                                   pool ("train" or "test": a fixed donor-level partition, so test episodes use unseen donors)

  python rl/builders/build_gtex_pool.py [--raw DIR]
  python rl/builders/build_gtex_pool.py --from-sub ~/Desktop/gtex_raw/sub   # reuse an earlier per-tissue .npy extract
"""
import argparse, gzip, hashlib, json, os, pathlib, sys
import numpy as np, pandas as pd
from scipy.optimize import nnls
RL = pathlib.Path(__file__).resolve().parent.parent
OUT = RL / "gtex_pool"
TISSUES = {"Whole": "Whole Blood", "Muscle": "Muscle - Skeletal", "Skin": "Skin - Sun Exposed (Lower leg)",
           "Adipose": "Adipose - Subcutaneous", "Thyroid": "Thyroid", "Lung": "Lung", "Pancreas": "Pancreas",
           "Esophagus": "Esophagus - Mucosa", "Stomach": "Stomach", "Liver": "Liver", "Testis": "Testis"}
SEXG = ["RPS4Y1", "DDX3Y", "KDM5D", "UTY", "EIF1AY"]
TEST_FRACTION = 0.3
donor = lambda s: "-".join(s.split("-")[:2])
pool_of = lambda d: "test" if int(hashlib.sha256(f"gtex-pool|{d}".encode()).hexdigest(), 16) % 1000 < TEST_FRACTION * 1000 else "train"

def load_raw(raw):
    sa = pd.read_csv(f"{raw}/GTEx_Analysis_v8_Annotations_SampleAttributesDS.txt", sep="\t", low_memory=False)
    with gzip.open(f"{raw}/GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_reads.gct.gz", "rt") as f:
        f.readline(); f.readline(); hdr = f.readline().rstrip("\n").split("\t")
    keep = sa[sa.SMTSD.isin(TISSUES.values()) & sa.SAMPID.isin(set(hdr[2:]))]
    df = pd.read_csv(f"{raw}/GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_reads.gct.gz", sep="\t", skiprows=2,
                     usecols=["Name", "Description"] + keep.SAMPID.tolist(), dtype={c: np.int32 for c in keep.SAMPID})
    genes = df[["Name", "Description"]]
    X = {t: (df[keep[keep.SMTSD == T].SAMPID].values.astype(np.int32), keep[keep.SMTSD == T].SAMPID.tolist()) for t, T in TISSUES.items()}
    return genes, X, sa

def load_sub(sub, raw):
    genes = pd.read_csv(f"{sub}/genes.tsv", sep="\t"); X = {}
    for t in TISSUES:
        f = [p for p in os.listdir(sub) if p.startswith(t + "_") and p.endswith(".npy")][0]
        X[t] = (np.load(f"{sub}/{f}").astype(np.int32), open(f"{sub}/{t}_ids.txt").read().split())
    return genes, X, pd.read_csv(f"{sub}/sample_attrs.tsv", sep="\t", low_memory=False)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--raw", default=os.path.join(os.environ.get("BIO_RL_RAW", os.path.expanduser("~/bio_rl_raw")), "gtex"))
    ap.add_argument("--from-sub", default=""); a = ap.parse_args()
    raw = a.raw
    if a.from_sub and not os.path.exists(f"{raw}/GTEx_Analysis_v8_Annotations_SubjectPhenotypesDS.txt"): raw = str(pathlib.Path(a.from_sub).parent)
    genes, X, sa = load_sub(a.from_sub, raw) if a.from_sub else load_raw(raw)
    ph = pd.read_csv(f"{raw}/GTEx_Analysis_v8_Annotations_SubjectPhenotypesDS.txt", sep="\t").set_index("SUBJID")
    sa = sa.set_index("SAMPID")
    # genes: expressed (CPM >= 1) in >= 20% of libraries of at least one tissue; always keep sex genes
    expd = np.zeros(len(genes), bool)
    for t, (M, ids) in X.items():
        cpm = M / M.sum(0) * 1e6; expd |= (cpm >= 1).mean(1) >= 0.2
    expd |= genes.Description.isin(SEXG + ["XIST"]).values
    gk = np.where(expd)[0]; print("genes kept", len(gk), "of", len(genes))
    OUT.mkdir(exist_ok=True)
    g = genes.iloc[gk].rename(columns={"Name": "gene_id", "Description": "gene_symbol"}).reset_index(drop=True); g.to_csv(OUT / "genes.tsv", sep="\t", index=False)
    sym = g.gene_symbol.values; xi = np.where(sym == "XIST")[0][0]; yg = np.where(np.isin(sym, SEXG))[0]
    # tissue profiles for the off-tissue screen (median CPM of 30 random libraries per tissue)
    rng = np.random.default_rng(0); prof = []
    for t, (M, ids) in X.items():
        Mk = M[gk].astype(float); c = Mk / Mk.sum(0) * 1e6; prof.append(np.median(c[:, rng.permutation(c.shape[1])[:30]], 1))
    prof = np.column_stack(prof); pg = np.where(prof.max(1) > 10)[0]; names = list(TISSUES)
    rows = []
    for ti, (t, (M, ids)) in enumerate(X.items()):
        Mk = M[gk]; np.save(OUT / f"counts_{t}.npy", np.ascontiguousarray(Mk.T.astype(np.int32)))
        cpm = Mk / Mk.sum(0) * 1e6; xv = cpm[xi]; yv = cpm[yg].sum(0)
        opp = np.minimum(xv / np.percentile(xv, 99), yv / np.percentile(yv, 99))
        for j, s in enumerate(ids):
            w, _ = nnls(prof[pg], cpm[pg, j]); w = w / w.sum() if w.sum() else w
            d = donor(s); r = sa.loc[s]; p = ph.loc[d]
            rows.append({"sample_id": s, "donor": d, "tissue": t, "sex": "male" if p.SEX == 1 else "female", "age": p.AGE,
                         "hardy": p.DTHHRDY, "RIN": r.SMRIN, "ischemic_min": r.SMTSISCH, "seq_batch": r.SMGEBTCH,
                         "exonic_rate": r.SMEXNCRT, "row": j, "opp_sex": round(float(opp[j]), 4),
                         "offtissue": round(float(max(w[k] for k in range(len(names)) if k != ti)), 4), "pool": pool_of(d)})
        print(t, Mk.shape[1], "libraries")
    s = pd.DataFrame(rows)
    s.to_csv(OUT / "samples.tsv", sep="\t", index=False)
    print(s.assign(sex_ok=s.opp_sex <= 0.02, tissue_ok=s.offtissue < 0.01).groupby(["tissue", "pool"])[["sex_ok", "tissue_ok"]].sum())
    print("pool size MB", round(sum(p.stat().st_size for p in OUT.iterdir()) / 1e6))

if __name__ == "__main__": main()
