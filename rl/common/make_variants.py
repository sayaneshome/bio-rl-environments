"""Generate variant episodes: same expert answer, different surface (random IDs, shuffled rows, hidden hints).

  python common/make_variants.py --env dbgap_harmonization --train-k 8 --test-k 1

Variants are defined by (base episode, seed) and rebuilt on demand, so only the episode list is stored:
episodes/train_variants.jsonl and episodes/test_variants.jsonl. Every variant is checked: the expert answer,
written in the variant's IDs, must score 1.0, and an empty answer must score below 0.1."""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
ap = argparse.ArgumentParser(); ap.add_argument("--env", required=True); ap.add_argument("--train-k", type=int, default=8); ap.add_argument("--test-k", type=int, default=1)
ap.add_argument("--no-check", action="store_true", help="skip the per-variant self-check (slow environments)")
a = ap.parse_args(); env = Env(a.env)
for split, k in (("train", a.train_k), ("test", a.test_k)):
    out = []; bad = 0
    for ep in env.episodes(split):
        for seed in range(1, k + 1):
            v = {**ep, "base_id": ep["episode_id"], "episode_id": f"{ep['episode_id']}~v{seed}", "variant": env.mod.sample_variant(ep["episode_id"], seed)}
            if not a.no_check:
                full = env.score(v, answer=env.expert_answer(v))["reward"]; empty = env.score(v, answer={})["reward"]
                if full < 0.999 or empty >= 0.1: bad += 1; continue
            out.append(v)
    with open(env.dir / f"episodes/{split}_variants.jsonl", "w") as f:
        for v in out: f.write(json.dumps(v) + "\n")
    print(f"{a.env} {split}: {len(out)} variants from {len(env.episodes(split))} episodes (k={k}) | failed self-check: {bad}")
