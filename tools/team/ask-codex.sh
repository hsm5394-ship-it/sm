#!/usr/bin/env bash
# Hand one task to Codex CLI (team member: code writing / refactoring).
# Usage: tools/team/ask-codex.sh "task description" [workdir] [sandbox]
#   sandbox: read-only (default, answers/reviews only) | workspace-write (may edit files)
# Prints only Codex's final answer on stdout. Progress logs go to stderr.
set -euo pipefail

if ! command -v codex >/dev/null 2>&1; then
  echo "codex is not installed. Run: tools/team/setup.sh" >&2
  exit 127
fi

prompt="${1:?usage: ask-codex.sh \"task\" [workdir] [read-only|workspace-write]}"
workdir="${2:-$(pwd)}"
sandbox="${3:-read-only}"
out="$(mktemp)"
trap 'rm -f "$out"' EXIT

codex exec \
  --cd "$workdir" \
  --sandbox "$sandbox" \
  --skip-git-repo-check \
  --color never \
  --output-last-message "$out" \
  "$prompt" >&2

cat "$out"
