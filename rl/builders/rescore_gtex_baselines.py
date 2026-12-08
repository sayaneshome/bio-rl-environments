"""Recompute baseline_reward for GTEx episodes after a reward change (keeps knobs, difficulty and variants).

  python rl/builders/rescore_gtex_baselines.py --envs gtex_contamination,gtex_confounded_de
"""
import argparse, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from build_gtex_rl import NAIVE
from common.env import Env
ap = argparse.ArgumentParser(); ap.add_argument("--envs", required=True); a = ap.parse_args()
for name in a.envs.split(","):
    env = Env(name); new = {}
    for split in ("train", "test"):
        eps = env.episodes(split)
        for ep in eps:
            w = pathlib.Path(tempfile.mkdtemp()); env.reset(ep, w)
            try: ep["baseline_reward"] = round(env.score(ep, answer=NAIVE[name](w))["reward"], 4)
            except Exception as e: print("failed", ep["episode_id"], e); ep["baseline_reward"] = None
            shutil.rmtree(w); new[ep["episode_id"]] = ep["baseline_reward"]
        (env.dir / f"episodes/{split}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in eps))
        vf = env.dir / f"episodes/{split}_variants.jsonl"
        if vf.exists():
            vs = [json.loads(l) for l in open(vf)]
            for v in vs: v["baseline_reward"] = new.get(v["base_id"], v.get("baseline_reward"))
            vf.write_text("".join(json.dumps(v) + "\n" for v in vs))
        b = [e["baseline_reward"] for e in eps if e["baseline_reward"] is not None]
        print(name, split, "baseline mean", round(sum(b) / len(b), 3), flush=True)
