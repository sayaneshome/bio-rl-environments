#!/bin/bash
# Grades /app/output against the hidden key. Prints reward in [0,1]; exit 0 if pass.
cd "$(dirname "$0")"
python3 -m pytest -q tests/test_outputs.py -rA
