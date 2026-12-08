# Running the environments in a container

One image serves two roles:
- **agent sandbox**: the workspace for one episode is mounted at `/workspace`, with no network;
- **grader**: the same image scores the workspace with the private keys mounted read-only.

The image holds the environment code and public data only. Answer keys, GTEx test salts and the GTEx pool are excluded by `.dockerignore`.

## Build
```
docker build -t bio-rl -f rl/docker/Dockerfile .        # from the repository root
```
Pinned to the versions the environments were tested with: Python 3.14, pandas 3.1.1, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1. The image was not built here (no Docker on the build machine).

## One episode, end to end
```bash
EP=gtex-cont-test-0003; ENV=gtex_contamination; WS=$PWD/ws_$EP; mkdir -p $WS

# 1. Build the workspace on the host (needs keys/ for GTEx generators and the GTEx pool)
python - <<PY
import sys; sys.path.insert(0, "rl"); from common.env import Env
env = Env("$ENV"); ep = next(e for e in env.episodes("test") if e["episode_id"] == "$EP"); env.reset(ep, "$WS")
PY

# 2. Agent sandbox: only the workspace, no network, no keys
docker run --rm --network none -v $WS:/workspace bio-rl  <your agent command>

# 3. Grade: keys mounted read-only into the grading container only
docker run --rm --network none \
  -v $WS:/workspace:ro \
  -v $PWD/rl/$ENV/keys:/opt/bio-rl/rl/$ENV/keys:ro \
  -v $PWD/rl/gtex_pool:/opt/bio-rl/rl/gtex_pool:ro \
  bio-rl python /opt/bio-rl/rl/common/grade.py --env $ENV --episode-id $EP --work /workspace
# -> {"reward": 0.87, "detection_f1": ..., "env": "gtex_contamination", "episode_id": "...", "reward_version": 2}
```

Notes:
- GTEx environments are generators. Grading recomputes the key from the seed, which needs the pool and, for test episodes, the salt in `keys/salt.txt`.
- dbGaP, OHDSI, ClinVar and CDISC graders read `keys/<split>_keys.json` (CDISC: `keys/adsl.csv`, `keys/adae.csv`).
- `grade.py` exits 0 when it grades (whatever the reward) and 2 for an unknown episode. It only reads the workspace.
