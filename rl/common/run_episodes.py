"""Run a Claude model blind on episodes of an environment (one fresh workspace per episode) and score each.

  python common/run_episodes.py --env dbgap_harmonization --split test --model opus --n 24 --workers 4
  python common/run_episodes.py --env ohdsi_phenotypes --split test --model haiku --episodes ohdsi-P0012,ohdsi-P0040

Each agent works in an empty temp folder holding only that episode's instruction, data and tools: no keys,
no grader, no internet. Results go to results/runs_<env>_<model>_<split>_<time>.csv (one row per episode)."""
import argparse, csv, json, os, pathlib, random, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
PROMPT = """You are being evaluated on a task. Work only inside the current folder ({work}). Do not read any other
directory and do not use the internet. Read instruction.md and complete the task exactly as specified, writing the
output file it asks for. Python with pandas and numpy is available as: {python}  (use it for the helper scripts too).
Keep your scripts in this folder. When finished, reply with one sentence summarising your answer."""
def run_one(env, ep, model, python, timeout_min, keep):
    work = pathlib.Path(tempfile.mkdtemp(prefix=f"{ep['episode_id'][:40]}_{model}_"))
    env.reset(ep, work); t0 = time.time(); status = "ok"
    for tries in range(4):   # the claude CLI can vanish briefly while it auto-updates
        if shutil.which("claude"): break
        time.sleep(30)
    try:
        p = subprocess.run([shutil.which("claude") or "claude", "-p", PROMPT.format(work=work, python=python), "--model", model,
                            "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep", "--output-format", "text"],
                           cwd=work, capture_output=True, text=True, timeout=timeout_min * 60)
        (work / "agent_reply.txt").write_text(p.stdout + "\n" + p.stderr)
    except subprocess.TimeoutExpired: status = "timeout"
    except FileNotFoundError: status = "claude_cli_missing"
    s = env.score(ep, work)
    row = {"date": time.strftime("%Y-%m-%d"), "env": env.dir.name, "split": ep["split"], "episode_id": ep["episode_id"],
           "difficulty": ep.get("difficulty"), "model": model, "reward": round(s["reward"], 4),
           "parts": json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k != "reward"}),
           "minutes": round((time.time() - t0) / 60, 1), "status": status, "work": str(work)}
    if not keep: shutil.rmtree(work, ignore_errors=True)
    return row
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True); ap.add_argument("--split", default="test"); ap.add_argument("--model", required=True)
    ap.add_argument("--n", type=int, default=0, help="sample n episodes, stratified by difficulty (0 = all)")
    ap.add_argument("--episodes", default="", help="comma-separated episode ids"); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--timeout-min", type=int, default=25)
    ap.add_argument("--python", default=sys.executable); ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    if not shutil.which("claude"): sys.exit("`claude` CLI not on PATH")
    env = Env(a.env); eps = env.episodes(a.split)
    if a.episodes: want = set(a.episodes.split(",")); eps = [e for e in eps if e["episode_id"] in want]
    elif a.n:
        rng = random.Random(a.seed); by = {}
        for e in eps: by.setdefault(e.get("difficulty"), []).append(e)
        for v in by.values(): rng.shuffle(v)
        pick = []; i = 0
        while len(pick) < min(a.n, len(eps)):
            for v in by.values():
                if i < len(v) and len(pick) < a.n: pick.append(v[i])
            i += 1
        eps = pick
    out = env.dir.parent / "results" / f"runs_{env.dir.name}_{a.model}_{a.split}_{time.strftime('%Y%m%d-%H%M%S')}.csv"; out.parent.mkdir(exist_ok=True); new = True
    with open(out, "a", newline="") as fh, cf.ThreadPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(fh, fieldnames=["date","env","split","episode_id","difficulty","model","reward","parts","minutes","status","work"])
        if new: w.writeheader()
        for r in ex.map(lambda e: run_one(env, e, a.model, a.python, a.timeout_min, a.keep), eps):
            w.writerow(r); fh.flush(); print(f"[{a.model}] {r['episode_id']} ({r['difficulty']}): {r['reward']:.3f} {r['minutes']}m {r['status']}", flush=True)
if __name__ == "__main__": main()
