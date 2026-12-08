"""Summarise blind runs: per environment x model x split, with error bars clustered by base episode.

  python common/analyze.py                                  # every results/runs_*.csv
  python common/analyze.py results/runs_ohdsi_*.csv --threshold 0.9

For each (env, split, model): mean reward and its standard error clustered by base episode (variants of one
episode are correlated copies, so they count once); pass@1, pass@k and pass^k (k = fewest attempts any episode
has; unbiased estimators, Chen et al. 2021 / tau-bench); the learnable band (episodes whose mean reward is in
(0.1, 0.9)); mixed outcomes (episodes with both a pass and a fail across attempts); and mean reward by difficulty.
Writes results/summary/summary.md and summary.csv."""
import argparse, glob, json, math, pathlib, sys
import numpy as np, pandas as pd
RES = pathlib.Path(__file__).resolve().parent.parent / "results"

def load(files):
    dfs = []
    for f in files:
        d = pd.read_csv(f)
        if d.empty: continue
        d["source"] = pathlib.Path(f).name
        if "attempt" not in d: d["attempt"] = 1
        if "base_id" not in d: d["base_id"] = d.episode_id.astype(str).str.split("~v").str[0]
        if "reward_version" not in d: d["reward_version"] = np.nan
        dfs.append(d)
    d = pd.concat(dfs, ignore_index=True)
    d = d[~d.status.astype(str).isin(["claude_cli_missing"])]
    d["split_kind"] = np.where(d.split.astype(str).str.contains("variant") | d.episode_id.astype(str).str.contains("~v"), "variants", "base")
    d.loc[d.source.str.contains("_nodata"), "split_kind"] = d.split_kind + " (no data)"   # memorisation-check runs
    return d

def comb(n, k): return math.comb(n, k) if 0 <= k <= n else 0
def pass_at_k(n, c, k): return 1.0 - comb(n - c, k) / comb(n, k) if n >= k else np.nan
def pass_hat_k(n, c, k): return comb(c, k) / comb(n, k) if n >= k else np.nan

def summarise(d, thr):
    rows = []
    for (env, kind, model), g in d.groupby(["env", "split_kind", "model"]):
        ep = g.groupby("episode_id").agg(base=("base_id", "first"), diff=("difficulty", "first"), n=("reward", "size"),
                                         c=("reward", lambda r: int((r >= thr).sum())), mean=("reward", "mean"))
        cl = ep.groupby("base")["mean"].mean(); nc = len(cl)
        k = int(ep.n.min())
        r = {"env": env, "split": kind, "model": model, "episodes": len(ep), "clusters": nc, "attempts": int(ep.n.sum()), "k": k,
             "mean": cl.mean(), "se": cl.std(ddof=1) / math.sqrt(nc) if nc > 1 else np.nan,
             "pass@1": float((ep.c / ep.n).mean()),
             f"pass@k": float(np.nanmean([pass_at_k(n, c, k) for n, c in zip(ep.n, ep.c)])) if k > 1 else np.nan,
             f"pass^k": float(np.nanmean([pass_hat_k(n, c, k) for n, c in zip(ep.n, ep.c)])) if k > 1 else np.nan,
             "learnable": float(((ep["mean"] > 0.1) & (ep["mean"] < 0.9)).mean()),
             "mixed": float(((ep.c > 0) & (ep.c < ep.n)).mean()) if k > 1 else np.nan,
             "reward_versions": ",".join(sorted({str(int(v)) for v in g.reward_version.dropna()})) or "?"}
        for t in ("easy", "medium", "hard"):
            x = ep[ep["diff"] == t]["mean"]; r[t] = x.mean() if len(x) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)

def to_md(s):
    f = lambda x, p=2: "" if pd.isna(x) else f"{x:.{p}f}"
    lines = ["| Env | Split | Model | Episodes (k) | Mean ± SE | Easy | Medium | Hard | pass@1 | pass@k | pass^k | Learnable | Mixed |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in s.sort_values(["env", "split", "model"]).iterrows():
        lines.append(f"| {r.env} | {r.split} | {r.model} | {r.episodes} ({r.k}) | {f(r['mean'])} ± {f(r.se)} | {f(r.easy)} | {f(r.medium)} | {f(r.hard)} | "
                     f"{f(r['pass@1'])} | {f(r['pass@k'])} | {f(r['pass^k'])} | {f(r.learnable)} | {f(r.mixed)} |")
    return "\n".join(lines)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="*"); ap.add_argument("--threshold", type=float, default=0.9)
    ap.add_argument("--outdir", default=str(RES / "summary")); a = ap.parse_args()
    files = a.files or sorted(f for f in glob.glob(str(RES / "runs_*.csv")) if "_rescored_" not in f)
    s = summarise(load(files), a.threshold)
    out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    s.round(4).to_csv(out / "summary.csv", index=False)
    md = f"# Calibration summary\n\nThreshold for a pass: reward >= {a.threshold}. SE is clustered by base episode. pass@k and pass^k use k = fewest attempts per episode (blank when k = 1). Learnable = share of episodes with mean reward in (0.1, 0.9). Mixed = share with both passes and fails across attempts.\n\nSources: {len(files)} run files.\n\n" + to_md(s) + "\n"
    (out / "summary.md").write_text(md); print(md)
