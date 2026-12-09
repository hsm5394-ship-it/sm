#!/usr/bin/env bash
# Hand one task to Antigravity CLI (team member: research, long documents, multimodal).
# Usage: tools/team/ask-agy.sh "task description" [workdir]
# Runs agy in headless (print) mode and prints only the response on stdout.
# agy must have been signed in once interactively (run `agy` and follow the URL + code).
set -euo pipefail

AGY="$(command -v agy || echo "$HOME/.local/bin/agy")"
if [ ! -x "$AGY" ]; then
  echo "agy is not installed. Run: tools/team/setup.sh" >&2
  exit 127
fi

prompt="${1:?usage: ask-agy.sh \"task\" [workdir]}"
workdir="${2:-$(pwd)}"

cd "$workdir"
"$AGY" -p "$prompt"
