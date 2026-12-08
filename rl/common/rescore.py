"""Rescore saved answers from a run CSV with the current reward (after a reward change).

  python common/rescore.py results/runs_gtex_contamination_opus-haiku_test_2026....csv
Writes <csv stem>_rescored_v<REWARD_VERSION>.csv next to it. Rows without a saved answer keep reward 0."""
import pathlib, sys, json
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
f = pathlib.Path(sys.argv[1]); d = pd.read_csv(f); RL = pathlib.Path(__file__).resolve().parent.parent
env = Env(d.env.iloc[0]); eps = {}
for s in d.split.unique(): eps.update({e["episode_id"]: e for e in env.episodes(s)})
def score(r):
    if not isinstance(r.get("answer_file"), str) or not r["answer_file"]: return 0.0
    p = RL / r["answer_file"]
    try: ans = env.mod.load_answer(p) if hasattr(env.mod, "load_answer") else json.load(open(p))
    except Exception: return 0.0
    return round(env.score(eps[r["episode_id"]], answer=ans)["reward"], 4)
d["reward_old"] = d.reward; d["reward"] = d.apply(score, axis=1); v = getattr(env.mod, "REWARD_VERSION", 1); d["reward_version"] = v
o = f.with_name(f"{f.stem}_rescored_v{v}.csv"); d.to_csv(o, index=False)
print(d.groupby("model")[["reward_old", "reward"]].mean().round(3).to_string()); print("->", o)
