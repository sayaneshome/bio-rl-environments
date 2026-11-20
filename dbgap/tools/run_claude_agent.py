"""Run a Claude model blind on one environment, using the Claude Code CLI (`claude -p`).

This is the setup used for every result in this benchmark: the model works in an empty folder that holds
only the task instruction and its input data, with shell and file tools, no answer key and no rubric.

Usage:
  python run_claude_agent.py --model opus --env ../environments/dbgap_harmonization_29cohorts [--attempts 3]
  # --model accepts any Claude Code model alias or ID: opus, sonnet, haiku, fable, claude-opus-5-5, ...

Requires: the `claude` CLI, logged in (`claude` then /login), and python3 with pandas + pytest for grading.
Results are appended to results/claude_runs.csv.
"""
import argparse, csv, os, pathlib, shutil, subprocess, sys, tempfile, time

PROMPT = """You are being evaluated on a task. Work only inside the current folder ({work}). Do not read any other
directory and do not use the internet. Read instruction.md and complete the task exactly as specified, writing
the output file it asks for. Python with pandas, numpy and scikit-learn is available as: {python}
Keep your scripts in this folder. When finished, reply with a short summary of your approach."""

def run_attempt(model, env, python, timeout_min, attempt):
    work = pathlib.Path(tempfile.mkdtemp(prefix=f"{env.name}_{model}_a{attempt}_"))
    shutil.copytree(env / "environment/data", work / "data"); (work / "output").mkdir()
    instr = (env / "instruction.md").read_text().replace("/app/data", str(work / "data")).replace("/app/output", str(work / "output"))
    (work / "instruction.md").write_text(instr)
    t0 = time.time()
    try:
        p = subprocess.run(["claude", "-p", PROMPT.format(work=work, python=python), "--model", model,
                            "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep", "--output-format", "text"],
                           cwd=work, capture_output=True, text=True, timeout=timeout_min * 60)
        (work / "agent_reply.txt").write_text(p.stdout + "\n" + p.stderr)
    except subprocess.TimeoutExpired:
        (work / "agent_reply.txt").write_text(f"timed out after {timeout_min} min")
    mins = (time.time() - t0) / 60
    outs = [f for f in (work / "output").glob("*") if f.is_file()]
    reward, detail = 0.0, "no output file (counted as 0)"
    if outs:
        e = dict(os.environ, OUTPUT=str(outs[0]), DATA=str(env / "environment/data"), REWARD_FILE=str(work / "reward.txt"))
        g = subprocess.run([python, "-m", "pytest", "-q", "-s", str(env / "tests/test_outputs.py")], env=e, capture_output=True, text=True)
        detail = " ".join(l for l in g.stdout.splitlines() if l.startswith(("age=", "REWARD", "calls=")))
        if (work / "reward.txt").exists(): reward = float((work / "reward.txt").read_text())
        elif "hidden/key.json" in (g.stdout + g.stderr): detail = "grading needs tests/hidden/key.json (not in public repo)"
        else: detail = "GRADER ERROR: " + (g.stdout + g.stderr).strip().splitlines()[-1][:200]
    return dict(reward=reward, minutes=round(mins, 1), detail=detail, work=str(work))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="Claude model alias or ID (opus, sonnet, haiku, fable, ...)")
    ap.add_argument("--env", required=True); ap.add_argument("--attempts", type=int, default=1)
    ap.add_argument("--python", default=sys.executable, help="python used by the agent and the grader")
    ap.add_argument("--timeout-min", type=int, default=120)
    a = ap.parse_args()
    if not shutil.which("claude"): sys.exit("The `claude` CLI is not on PATH. Install Claude Code and log in first.")
    chk = subprocess.run([a.python, "-c", "import pandas, numpy, sklearn, pytest"], capture_output=True, text=True)
    if chk.returncode: sys.exit(f"{a.python} is missing pandas/numpy/scikit-learn/pytest; install them first:\n{chk.stderr.strip()}")
    env = pathlib.Path(os.path.expanduser(a.env)).resolve()
    out = pathlib.Path(__file__).resolve().parent.parent / "results" / "claude_runs.csv"; new = not out.exists()
    with open(out, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["date", "env", "model", "attempt", "reward", "minutes", "detail", "work"])
        if new: w.writeheader()
        for i in range(1, a.attempts + 1):
            r = run_attempt(a.model, env, a.python, a.timeout_min, i)
            print(f"[{a.model}] attempt {i}: reward {r['reward']:.3f}  ({r['detail']})  {r['minutes']} min  -> {r['work']}")
            w.writerow({"date": time.strftime("%Y-%m-%d"), "env": env.name, "model": a.model, "attempt": i, **r}); fh.flush()

if __name__ == "__main__":
    main()
