"""Keep the episodes a target model sometimes passes and sometimes fails (DAPO-style dynamic sampling, offline).

  python common/filter_episodes.py --env ohdsi_phenotypes --split train --model haiku --lo 0.1 --hi 0.9
  python common/filter_episodes.py --env gtex_contamination --split train --model haiku --runs results/runs_gtex_contamination_*.csv

Pass rate per episode = share of attempts with reward >= --threshold (default 0.9). With one attempt per episode,
the mean reward is used instead. Episodes inside [lo, hi] go to episodes/<split>_learnable.jsonl. Episodes with
no runs are left out unless --keep-unrun. A report goes to results/summary/learnable_<env>_<model>_<split>.md."""
import argparse, glob, json, pathlib, sys
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
ap = argparse.ArgumentParser(); ap.add_argument("--env", required=True); ap.add_argument("--split", default="train"); ap.add_argument("--model", required=True)
ap.add_argument("--runs", nargs="*", default=None); ap.add_argument("--lo", type=float, default=0.1); ap.add_argument("--hi", type=float, default=0.9)
ap.add_argument("--threshold", type=float, default=0.9); ap.add_argument("--keep-unrun", action="store_true"); a = ap.parse_args()
env = Env(a.env); res = env.dir.parent / "results"
files = a.runs or sorted(f for f in glob.glob(str(res / f"runs_{a.env}_*.csv")) if "_nodata" not in f)   # skip memorisation-check runs
d = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
d = d[(d.model == a.model) & (d.status.astype(str) != "claude_cli_missing")]
g = d.groupby("episode_id").reward.agg(["size", "mean", lambda r: (r >= a.threshold).mean()]); g.columns = ["n", "mean", "pass_rate"]
g["rate"] = g.pass_rate.where(g.n > 1, g["mean"])
eps = env.episodes(a.split); keep, stats = [], {"too_easy": 0, "too_hard": 0, "learnable": 0, "unrun": 0}
for e in eps:
    if e["episode_id"] not in g.index:
        stats["unrun"] += 1
        if a.keep_unrun: keep.append(e)
        continue
    r = g.at[e["episode_id"], "rate"]
    if r > a.hi: stats["too_easy"] += 1
    elif r < a.lo: stats["too_hard"] += 1
    else: stats["learnable"] += 1; keep.append({**e, f"pass_rate_{a.model}": round(float(r), 3)})
out = env.dir / f"episodes/{a.split}_learnable.jsonl"; out.write_text("".join(json.dumps(e) + "\n" for e in keep))
rep = (f"# Learnable episodes: {a.env} / {a.split} / {a.model}\n\nBand [{a.lo}, {a.hi}] on {'pass rate' if (g.n > 1).any() else 'mean reward'} "
       f"(pass = reward >= {a.threshold}); {len(files)} run files.\n\n| Kept (learnable) | Too easy | Too hard | No runs |\n|---|---|---|---|\n"
       f"| {stats['learnable']} | {stats['too_easy']} | {stats['too_hard']} | {stats['unrun']}{' (kept)' if a.keep_unrun else ''} |\n\nWritten: {out.relative_to(env.dir.parent)} ({len(keep)} episodes)\n")
(res / "summary").mkdir(parents=True, exist_ok=True); (res / "summary" / f"learnable_{a.env}_{a.model}_{a.split}.md").write_text(rep); print(rep)
