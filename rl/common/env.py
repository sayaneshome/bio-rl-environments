"""Shared RL-environment interface for every environment in rl/.

    from common.env import Env, ENVS
    env = Env("dbgap_harmonization")
    ep = env.episodes("train")[0]
    work = env.reset(ep, "/tmp/ws")        # builds the agent's workspace (instruction.md, data, tools)
    ... agent writes the file named by env.output_file ...
    env.score(ep, work)                    # -> {"reward": 0.0-1.0, ...component scores}

Splits: "train", "test", and "train_variants" / "test_variants" (same expert answers, changed surface; see
common/make_variants.py).

Every environment folder holds an episode.py with:
    OUTPUT_FILE                      path of the agent's answer inside the workspace
    make_workspace(ep, work, key)    write instruction.md, data and tools; never the key
    reward(ep, answer, key)          -> {"reward": float in [0, 1], ...}
    sample_variant(base_id, seed)    -> dict of surface changes (optional)
    key_in_episode_ids(ep, key)      -> the expert answer in this episode's IDs (for self-checks)
    load_answer(path)                (optional) parse a non-JSON answer file
    key_for(ep)                      (optional) compute the key instead of reading keys/<split>_keys.json
                                     (used by generator environments such as GTEx)

Keys live in <env>/keys/ and are never copied into a workspace. They are not in the public repository.
"""
import importlib.util, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
ENVS = sorted(p.parent.name for p in ROOT.glob("*/episode.py"))
class Env:
    def __init__(self, name):
        self.dir = ROOT / name
        if not (self.dir / "episode.py").exists(): raise ValueError(f"unknown environment {name!r}; have {ENVS}")
        spec = importlib.util.spec_from_file_location(f"{name}_episode", self.dir / "episode.py")
        self.mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.mod)
        self.output_file = self.mod.OUTPUT_FILE
        self._keys = {}
    def episodes(self, split):
        return [json.loads(l) for l in open(self.dir / f"episodes/{split}.jsonl")]
    def key(self, ep):
        if hasattr(self.mod, "key_for"): return self.mod.key_for(ep)
        s = ep["split"]
        if s not in self._keys: self._keys[s] = json.load(open(self.dir / f"keys/{s}_keys.json"))
        return self._keys[s][ep.get("base_id", ep["episode_id"])]
    def reset(self, ep, work):
        return self.mod.make_workspace(ep, work, key=self.key(ep))
    def score(self, ep, work=None, answer=None):
        if answer is None:
            f = pathlib.Path(work) / self.mod.OUTPUT_FILE
            try: answer = self.mod.load_answer(f) if hasattr(self.mod, "load_answer") else json.load(open(f))
            except Exception as e: return {"reward": 0.0, "error": f"no valid {self.mod.OUTPUT_FILE}: {type(e).__name__}"}
        r = self.mod.reward(ep, answer, self.key(ep))
        r["reward"] = float(min(1.0, max(0.0, r["reward"])))
        return r
    def expert_answer(self, ep):
        return self.mod.key_in_episode_ids(ep, self.key(ep))
