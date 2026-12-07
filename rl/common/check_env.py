"""Self-check an environment: on every (or a sample of) episode, the expert answer must score 1.0, an empty
answer must score below 0.1, and the workspace must not contain the key.

  python common/check_env.py --env clinvar_reclassification            # all base episodes, score-only
  python common/check_env.py --env gtex_provenance --n 5 --workspace   # also build workspaces and scan for leaks
"""
import argparse, json, pathlib, random, sys, tempfile, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
ap = argparse.ArgumentParser(); ap.add_argument("--env", required=True); ap.add_argument("--splits", default="train,test,train_variants,test_variants")
ap.add_argument("--n", type=int, default=0, help="sample n episodes per split (0 = all)"); ap.add_argument("--workspace", action="store_true")
a = ap.parse_args(); env = Env(a.env); ok = True
for split in a.splits.split(","):
    try: eps = env.episodes(split)
    except FileNotFoundError: print(f"{split}: (none)"); continue
    if a.n: eps = random.Random(0).sample(eps, min(a.n, len(eps)))
    full = [env.score(e, answer=env.expert_answer(e))["reward"] for e in eps]
    empty = [env.score(e, answer={})["reward"] for e in eps]
    bad = sum(f < 0.999 for f in full) + sum(x >= 0.1 for x in empty); ok &= bad == 0
    print(f"{split}: {len(eps)} episodes | expert min {min(full):.3f} | empty max {max(empty):.3f} | failures {bad}")
    if a.workspace:
        for e in eps[: max(1, min(len(eps), a.n or 3))]:
            w = pathlib.Path(tempfile.mkdtemp()); env.reset(e, w)
            names = [p.name for p in w.rglob("*")]
            leak = [n for n in names if "key" in n.lower() or "solution" in n.lower() or "hidden" in n.lower()]
            if leak: ok = False; print(f"  LEAK? {e['episode_id']}: {leak}")
            if not (w / "instruction.md").exists(): ok = False; print(f"  no instruction.md: {e['episode_id']}")
            shutil.rmtree(w)
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
