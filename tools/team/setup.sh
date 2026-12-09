#!/usr/bin/env bash
# Install the team's CLIs. Safe to run again: it skips what is already installed.
# Works on Linux and macOS (desktop, Orca, or a cloud session).
set -uo pipefail

if ! command -v codex >/dev/null 2>&1; then
  echo "Installing Codex CLI..."
  npm install -g @openai/codex
fi

if ! command -v agy >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/agy" ]; then
  echo "Installing Antigravity CLI (official installer)..."
  curl -fsSL https://antigravity.google/cli/install.sh | bash
fi

cat <<'EOF'

Next, sign in once on each machine:
  Codex:        codex login               (desktop: browser opens)
                codex login --device-auth (phone/cloud: open the URL, type the code)
  Antigravity:  agy                       (follow the sign-in; on a remote/cloud
                                           machine it prints a URL, then you paste back the code)
EOF
