"""Grade one workspace and print the reward as JSON (for graders running inside a container or CI).

  python common/grade.py --env gtex_contamination --episode-id gtex-cont-test-0003 --work /workspace
  python common/grade.py --env ohdsi_phenotypes --episode-id ohdsi-P0012~v3 --split test_variants --work /workspace

Exit code 0 when graded (whatever the reward), 2 when the episode is unknown. The workspace is only read."""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
ap = argparse.ArgumentParser(); ap.add_argument("--env", required=True); ap.add_argument("--episode-id", required=True)
ap.add_argument("--work", required=True); ap.add_argument("--split", default="", help="search only this split (default: all splits)"); a = ap.parse_args()
env = Env(a.env)
splits = [a.split] if a.split else [p.stem for p in sorted((env.dir / "episodes").glob("*.jsonl"))]
ep = next((e for s in splits for e in env.episodes(s) if e["episode_id"] == a.episode_id), None)
if ep is None: print(json.dumps({"error": f"unknown episode {a.episode_id}"})); sys.exit(2)
r = env.score(ep, a.work); r.update(env=a.env, episode_id=a.episode_id, reward_version=getattr(env.mod, "REWARD_VERSION", 1))
print(json.dumps(r, default=float))
