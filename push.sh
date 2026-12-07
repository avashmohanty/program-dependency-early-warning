#!/usr/bin/env bash
# Usage: ./push.sh <repo-name>   (creates the GitHub repo if gh CLI is logged in)
set -euo pipefail
REPO_NAME="${1:?usage: push.sh <repo-name>}"
OWNER="avashmohanty"
cd "$(dirname "$0")"
git init -q 2>/dev/null || true
git add -A
git commit -qm "Initial commit: ${REPO_NAME}" || echo "nothing new to commit"
git branch -M main
if ! git remote get-url origin >/dev/null 2>&1; then
  if command -v gh >/dev/null 2>&1; then
    gh repo create "${OWNER}/${REPO_NAME}" --public --source=. --remote=origin --push
    exit 0
  fi
  git remote add origin "https://github.com/${OWNER}/${REPO_NAME}.git"
fi
git push -u origin main
