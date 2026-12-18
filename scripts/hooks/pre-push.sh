#!/usr/bin/env bash
# Pre-push gate compatible with ~/.githooks/pre-push.
# Forwards git push ref lines on stdin to bin/public-hygiene-check.py --mode push,
# then runs fast repository hygiene/integrity tests if present.
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"

python3 "$REPO_ROOT/bin/public-hygiene-check.py" --mode push --repo "$REPO_ROOT"

if [ -f "$REPO_ROOT/test-skills.sh" ]; then
  if ! out="$(bash "$REPO_ROOT/test-skills.sh" 2>&1)"; then
    printf '%s\n' "$out" >&2
    exit 1
  fi
fi
