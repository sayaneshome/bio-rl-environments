"""Order episodes from easy to hard and emit staged training splits.

  python common/curriculum.py --env gtex_contamination --split train --stages 3
  python common/curriculum.py --env dbgap_harmonization --split train --stages 4 --by baseline

Ordering key (--by):
  auto      difficulty_score if the episodes have one (GTEx knob score), else baseline_reward, else the difficulty tier
  knobs     difficulty_score (higher = harder)
  baseline  baseline_reward (higher = easier)
  tier      easy < medium < hard
  pass:<model>  pass_rate_<model> from common/filter_episodes.py (higher = easier)
Ties are broken by the tier and then a fixed shuffle. Writes episodes/<split>_curriculum_stage<i>.jsonl, each
stage a contiguous block of the ordering, and prints the mean key per stage."""
import argparse, json, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
TIER = {"easy": 0, "medium": 1, "hard": 2}
def hardness(e, by):
    if by == "auto": by = "knobs" if e.get("difficulty_score") is not None else ("baseline" if e.get("baseline_reward") is not None else "tier")
    if by == "knobs": return float(e["difficulty_score"])
    if by == "baseline": return -float(e["baseline_reward"]) if e.get("baseline_reward") is not None else 0.0
    if by == "tier": return TIER.get(e.get("difficulty"), 1)
    if by.startswith("pass:"): return -float(e.get(f"pass_rate_{by[5:]}", 0.5))
    raise ValueError(by)
def order(eps, by="auto", seed=0):
    r = random.Random(seed); eps = list(eps); r.shuffle(eps)
    return sorted(eps, key=lambda e: (hardness(e, by), TIER.get(e.get("difficulty"), 1)))
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--env", required=True); ap.add_argument("--split", default="train")
    ap.add_argument("--stages", type=int, default=3); ap.add_argument("--by", default="auto"); a = ap.parse_args()
    env = Env(a.env); eps = order(env.episodes(a.split), a.by); n = len(eps)
    for i in range(a.stages):
        st = eps[i * n // a.stages:(i + 1) * n // a.stages]
        (env.dir / f"episodes/{a.split}_curriculum_stage{i + 1}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in st))
        tiers = {t: sum(e.get("difficulty") == t for e in st) for t in TIER}
        bl = [e["baseline_reward"] for e in st if e.get("baseline_reward") is not None]
        print(f"stage {i + 1}: {len(st)} episodes | tiers {tiers} | mean baseline {sum(bl) / len(bl):.3f}" if bl else f"stage {i + 1}: {len(st)} episodes | tiers {tiers}")
