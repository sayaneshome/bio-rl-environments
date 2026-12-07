"""Shared helpers for the GTEx generator environments (gtex_provenance, gtex_confounded_de, gtex_contamination).

Every episode is generated on demand from the GTEx source pool (built by builders/build_gtex_pool.py; location
rl/gtex_pool/ or $BIO_RL_GTEX_POOL) and a per-episode seed:
  - train episodes: seed = sha256("train|<episode_id>"), public and reproducible;
  - test episodes:  seed = sha256("<salt>|<episode_id>"), where the salt comes from $BIO_RL_TEST_SALT or
    <env>/keys/salt.txt. Keep the salt private: without it the test episodes' planted answers cannot be rebuilt.
The pool's donors are split once into fixed train/test partitions, so test episodes only use unseen donors.
"""
import functools, hashlib, os, pathlib, secrets
import numpy as np, pandas as pd
RL = pathlib.Path(__file__).resolve().parent.parent
POOL = pathlib.Path(os.environ.get("BIO_RL_GTEX_POOL", RL / "gtex_pool"))
TISSUE_NAMES = {"Whole": "Whole Blood", "Muscle": "Muscle - Skeletal", "Skin": "Skin - Sun Exposed (Lower leg)",
                "Adipose": "Adipose - Subcutaneous", "Thyroid": "Thyroid", "Lung": "Lung", "Pancreas": "Pancreas",
                "Esophagus": "Esophagus - Mucosa", "Stomach": "Stomach", "Liver": "Liver", "Testis": "Testis"}

def _need_pool():
    if not (POOL / "samples.tsv").exists():
        raise FileNotFoundError(f"GTEx pool not found at {POOL}. Build it with: python rl/builders/build_gtex_pool.py (see its docstring)")

@functools.lru_cache(maxsize=1)
def samples():
    _need_pool(); return pd.read_csv(POOL / "samples.tsv", sep="\t")

@functools.lru_cache(maxsize=1)
def genes():
    _need_pool(); return pd.read_csv(POOL / "genes.tsv", sep="\t")

@functools.lru_cache(maxsize=16)
def counts(tissue):
    """(n_samples, n_genes) int32 memory-map; row i is samples() row with tissue==tissue and row==i."""
    _need_pool(); return np.load(POOL / f"counts_{tissue}.npy", mmap_mode="r")

def library(tissue, row):
    return np.asarray(counts(tissue)[row], dtype=np.int64)

def _salt(env_dir):
    s = os.environ.get("BIO_RL_TEST_SALT")
    if s: return s
    f = pathlib.Path(env_dir) / "keys" / "salt.txt"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(secrets.token_hex(16))
        print(f"[gtex] created a new private test salt at {f}")
    return f.read_text().strip()

def seed(env_dir, split, name):
    """Integer seed for a name (an episode id, or base id + purpose). Test seeds depend on the private salt."""
    pre = _salt(env_dir) if split.startswith("test") else "train"
    return int(hashlib.sha256(f"{pre}|{name}".encode()).hexdigest()[:15], 16)

def write_counts(path, M, cols, gidx, hide_symbols=False):
    """M: genes x libraries (rows follow gidx into genes())."""
    g = genes(); df = pd.DataFrame(np.asarray(M, dtype=np.int64), columns=cols)
    if not hide_symbols: df.insert(0, "gene_symbol", g.gene_symbol.values[gidx])
    df.insert(0, "gene_id", g.gene_id.values[gidx])
    df.to_csv(path, sep="\t", index=False, compression={"method": "gzip", "compresslevel": 4})

def expressed(tissues, min_cpm=1.0, min_frac=0.2, n=60):
    """Gene indices expressed in at least one of the tissues (from up to n libraries each)."""
    keep = np.zeros(len(genes()), bool)
    for t in tissues:
        M = np.asarray(counts(t)[:n], dtype=float); cpm = M / M.sum(1, keepdims=True) * 1e6
        keep |= (cpm >= min_cpm).mean(0) >= min_frac
    return np.where(keep)[0]

def sex_genes():
    sym = genes().gene_symbol.values
    return np.where(sym == "XIST")[0][0], np.where(np.isin(sym, ["RPS4Y1", "DDX3Y", "KDM5D", "UTY", "EIF1AY"]))[0]
