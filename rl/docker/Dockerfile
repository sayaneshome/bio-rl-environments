# Offline sandbox for the bio RL environments: the agent's workspace and the grader run in the same image.
#   docker build -t bio-rl -f rl/docker/Dockerfile .          (from the repository root)
# The image holds the environment code and public data, never keys: mount rl/<env>/keys read-only only into the
# grading container, never into the agent's container. Run agents with --network none (no internet at runtime).
FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN pip install --no-cache-dir pandas==3.1.1 numpy==2.5.5 scipy==1.18.1 scikit-learn==1.9.1
WORKDIR /opt/bio-rl
COPY rl/common ./rl/common
COPY rl/cdisc_adam ./rl/cdisc_adam
COPY rl/clinvar_reclassification ./rl/clinvar_reclassification
COPY rl/dbgap_harmonization ./rl/dbgap_harmonization
COPY rl/ohdsi_phenotypes ./rl/ohdsi_phenotypes
COPY rl/gtex_provenance ./rl/gtex_provenance
COPY rl/gtex_confounded_de ./rl/gtex_confounded_de
COPY rl/gtex_contamination ./rl/gtex_contamination
# keys/ and the GTEx pool are excluded by .dockerignore; mount them at run time where needed.
RUN useradd -m agent && mkdir -p /workspace && chown agent /workspace
USER agent
WORKDIR /workspace
CMD ["bash"]
