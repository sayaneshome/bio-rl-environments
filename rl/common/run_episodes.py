"""Run Claude models blind on episodes of an environment (one fresh workspace per attempt) and score each.

  python common/run_episodes.py --env dbgap_harmonization --split test --model opus --n 24 --workers 4
  python common/run_episodes.py --env ohdsi_phenotypes --split test --models opus,haiku --k 4 --workers 6
  python common/run_episodes.py --env ohdsi_phenotypes --split test --models opus,haiku --k 4 --resume results/runs_ohdsi_....csv
  python common/run_episodes.py --env ohdsi_phenotypes --split test --model haiku --episodes ohdsi-P0012,ohdsi-P0040

Each agent works in an empty temp folder holding only that episode's instruction, data and tools: no keys,
no grader, no internet. Results go to results/runs_<env>_<models>_<split>_<time>.csv, one row per
(episode, model, attempt). With --k > 1 every attempt gets its own workspace. The agent's answer file is saved
to results/answers/<run>/ so runs can be rescored after a reward change (common/rescore.py). --resume appends
to an existing CSV and skips (episode, model, attempt) rows already in it."""
import argparse, csv, json, os, pathlib, random, shutil, subprocess, sys, tempfile, threading, time, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common.env import Env
PROMPT = """You are being evaluated on a task. Work only inside the current folder ({work}). Do not read any other
directory and do not use the internet. Read instruction.md and complete the task exactly as specified, writing the
output file it asks for. Python with pandas and numpy is available as: {python}  (use it for the helper scripts too).
Keep your scripts in this folder. When finished, reply with one sentence summarising your answer."""
FIELDS = ["date", "env", "split", "episode_id", "base_id", "difficulty", "model", "attempt", "reward", "reward_version", "parts",
          "minutes", "status", "cost_usd", "answer_file", "work", "tokens"]

def call_claude(prompt, model, work, timeout_min):
    """Run `claude -p` in work; returns (status, cost_usd)."""
    for _ in range(4):   # the claude CLI can vanish briefly while it auto-updates
        if shutil.which("claude"): break
        time.sleep(30)
    try:
        p = subprocess.run([shutil.which("claude") or "claude", "-p", prompt, "--model", model,
                            "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep", "--output-format", "json"],
                           cwd=work, capture_output=True, text=True, timeout=timeout_min * 60)
        cost = None
        try: j = json.loads(p.stdout); cost = j.get("total_cost_usd") or j.get("cost_usd"); text = j.get("result", "")
        except Exception: text = p.stdout
        (pathlib.Path(work) / "agent_reply.txt").write_text(str(text) + "\n" + p.stderr)
        return ("ok" if p.returncode == 0 else f"exit_{p.returncode}"), cost
    except subprocess.TimeoutExpired: return "timeout", None
    except FileNotFoundError: return "claude_cli_missing", None

OPENAI_PREFIXES = ("gpt-", "o1", "o3", "o4", "codex-")
def is_openai(model): return model.startswith(OPENAI_PREFIXES)
def call_codex(prompt, model, work, timeout_min):
    """Run OpenAI's Codex CLI (`codex exec`) in work, the counterpart of `claude -p`: same prompt, shell + file tools,
    workspace-write sandbox (network off), no approvals. Returns (status, cost_usd=None); token usage -> work/usage.json."""
    exe = shutil.which("codex")
    if not exe: return "codex_cli_missing", None
    try:
        p = subprocess.run([exe, "exec", "-m", model, "--sandbox", "workspace-write", "--skip-git-repo-check", "--ephemeral",
                            "--json", "-c", 'approval_policy="never"', "-C", str(work), prompt],
                           cwd=work, capture_output=True, text=True, timeout=timeout_min * 60, stdin=subprocess.DEVNULL)
        usage = {}; err = ""; texts = []
        for line in p.stdout.splitlines():
            try: e = json.loads(line)
            except Exception: continue
            if e.get("type") == "turn.completed":
                for k, v in (e.get("usage") or {}).items(): usage[k] = usage.get(k, 0) + (v or 0)
            elif e.get("type") in ("error", "turn.failed"): err = json.dumps(e)[:300]
            elif e.get("type") == "item.completed" and (e.get("item") or {}).get("type") == "agent_message": texts.append(e["item"].get("text", ""))
        (pathlib.Path(work) / "agent_reply.txt").write_text("\n".join(texts) + "\n" + err + "\n" + p.stderr[-2000:])
        (pathlib.Path(work) / "usage.json").write_text(json.dumps(usage))
        if "Quota exceeded" in err: return "openai_quota_exceeded", None
        return ("ok" if p.returncode == 0 and not err else f"exit_{p.returncode}" if p.returncode else "agent_error"), None
    except subprocess.TimeoutExpired: return "timeout", None

def run_one(env, ep, model, attempt, a, answers_dir, prepare=None, prompt=PROMPT):
    work = pathlib.Path(tempfile.mkdtemp(prefix=f"{ep['episode_id'][:40]}_{model}_a{attempt}_"))
    env.reset(ep, work)
    if prepare: prepare(env, ep, work)
    t0 = time.time()
    call = call_codex if is_openai(model) else call_claude
    status, cost = call(prompt.format(work=work, python=a.python), model, work, a.timeout_min)
    tokens = (work / "usage.json").read_text() if (work / "usage.json").exists() else ""
    s = env.score(ep, work)
    out = work / env.output_file; saved = ""
    if out.exists():
        dst = answers_dir / f"{ep['episode_id'].replace('/', '_')}__{model}__a{attempt}{out.suffix}"; dst.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree(out, dst, dirs_exist_ok=True) if out.is_dir() else shutil.copy(out, dst)); saved = str(dst.relative_to(env.dir.parent))
    row = {"date": time.strftime("%Y-%m-%d"), "env": env.dir.name, "split": ep["split"], "episode_id": ep["episode_id"],
           "base_id": ep.get("base_id", ep["episode_id"]), "difficulty": ep.get("difficulty"), "model": model, "attempt": attempt,
           "reward": round(s["reward"], 4), "reward_version": getattr(env.mod, "REWARD_VERSION", 1),
           "parts": json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k != "reward"}),
           "minutes": round((time.time() - t0) / 60, 1), "status": status, "cost_usd": cost, "answer_file": saved, "work": str(work), "tokens": tokens}
    if not a.keep: shutil.rmtree(work, ignore_errors=True)
    return row

def pick_episodes(eps, n, seed):
    """Stratified by difficulty: round-robin over tiers after shuffling each."""
    rng = random.Random(seed); by = {}
    for e in eps: by.setdefault(e.get("difficulty"), []).append(e)
    for v in by.values(): rng.shuffle(v)
    pick = []; i = 0
    while len(pick) < min(n, len(eps)):
        for v in by.values():
            if i < len(v) and len(pick) < n: pick.append(v[i])
        i += 1
    return pick

def add_args(ap):
    ap.add_argument("--env", required=True); ap.add_argument("--split", default="test")
    ap.add_argument("--model", default="", help="one model (kept for compatibility)"); ap.add_argument("--models", default="", help="comma-separated models")
    ap.add_argument("--k", type=int, default=1, help="attempts per episode and model")
    ap.add_argument("--n", type=int, default=0, help="sample n episodes, stratified by difficulty (0 = all)")
    ap.add_argument("--episodes", default="", help="comma-separated episode ids"); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--timeout-min", type=int, default=25)
    ap.add_argument("--python", default=sys.executable); ap.add_argument("--keep", action="store_true")
    ap.add_argument("--resume", default="", help="existing run CSV to append to; finished rows are skipped")
    ap.add_argument("--out", default="", help="output CSV (default: results/runs_<env>_<models>_<split>_<time>.csv)")

def run(a, prepare=None, prompt=PROMPT, tag=""):
    models = [m for m in (a.models or a.model).split(",") if m]
    if not models: sys.exit("give --model or --models")
    if not shutil.which("claude"): sys.exit("`claude` CLI not on PATH")
    env = Env(a.env); eps = env.episodes(a.split)
    if a.episodes: want = set(a.episodes.split(",")); eps = [e for e in eps if e["episode_id"] in want]
    elif a.n: eps = pick_episodes(eps, a.n, a.seed)
    res = env.dir.parent / "results"
    out = pathlib.Path(a.resume or a.out or res / f"runs_{env.dir.name}{tag}_{'-'.join(models)}_{a.split}_{time.strftime('%Y%m%d-%H%M%S')}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists() and out.stat().st_size:
        with open(out) as fh:
            for r in csv.DictReader(fh):
                if r.get("status") in ("ok", "timeout") or r.get("status", "").startswith("exit_"): done.add((r["episode_id"], r["model"], int(r.get("attempt") or 1)))
    jobs = [(e, m, k) for k in range(1, a.k + 1) for m in models for e in eps if (e["episode_id"], m, k) not in done]
    answers_dir = res / "answers" / out.stem
    print(f"{env.dir.name}/{a.split}: {len(eps)} episodes x {len(models)} models x k={a.k} -> {len(jobs)} jobs to run ({len(done)} already done) -> {out}", flush=True)
    new = not (out.exists() and out.stat().st_size); lock = threading.Lock(); rows = []; t0 = time.time()
    with open(out, "a", newline="") as fh, cf.ThreadPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        if new: w.writeheader(); fh.flush()
        futs = [ex.submit(run_one, env, e, m, k, a, answers_dir, prepare, prompt) for e, m, k in jobs]
        for f in cf.as_completed(futs):
            r = f.result()
            with lock:
                w.writerow(r); fh.flush(); rows.append(r)
                print(f"[{r['model']} a{r['attempt']}] {r['episode_id']} ({r['difficulty']}): {r['reward']:.3f} {r['minutes']}m {r['status']}  [{len(rows)}/{len(jobs)}]", flush=True)
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min wall clock. Output: {out}")
    for m in models:
        rm = [r for r in rows if r["model"] == m]
        if not rm: continue
        cost = sum(float(r["cost_usd"]) for r in rm if r["cost_usd"] not in (None, ""))
        print(f"  {m}: {len(rm)} attempts | mean reward {sum(r['reward'] for r in rm) / len(rm):.3f} | agent minutes {sum(r['minutes'] for r in rm):.0f}"
              f" | cost ${cost:.2f} | not ok: {sum(r['status'] != 'ok' for r in rm)}")
    return out

def main():
    ap = argparse.ArgumentParser(); add_args(ap); run(ap.parse_args())
if __name__ == "__main__": main()
