"""Memorisation check: run episodes with the data and tools withheld (instruction only) and score the answer.
A high score means the model can reproduce the expert answer from its training data, not from the episode.

  python common/memorization_check.py --env ohdsi_phenotypes --split test --model haiku --n 3
  python common/memorization_check.py --env dbgap_harmonization --split test --models haiku,opus --n 24 --workers 4

Uses the run_episodes machinery (same flags, --k, --resume). Output: results/runs_<env>_nodata_<models>_<split>_<time>.csv.
Compare with the normal runs: on base episodes, IDs are the real public ones, so recall is possible; on variants
(random IDs) recall should score ~0 by construction."""
import argparse, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); from common import run_episodes as R
NOTE = """

## Data withheld in this episode
The data files and helper tools mentioned above are **not provided**. Answer from your own knowledge only, in exactly
the output format described above (use the identifiers you believe the real data would contain). Do not search the
filesystem for the data.
"""
PROMPT = R.PROMPT.replace("Read instruction.md and complete", "Read instruction.md (its data files are deliberately withheld) and complete")
def withhold(env, ep, work):
    for p in work.iterdir():
        if p.name in ("instruction.md", "output"): continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    (work / "output").mkdir(exist_ok=True)
    (work / "instruction.md").write_text((work / "instruction.md").read_text() + NOTE)
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); R.add_args(ap); a = ap.parse_args()
    R.run(a, prepare=withhold, prompt=PROMPT, tag="_nodata")
