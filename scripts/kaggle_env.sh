#!/usr/bin/env bash
# Decodes the Kaggle API token from a base64-encoded env var (KAGGLE_TOK_B64)
# and exports it the way the `kaggle` CLI expects. Keeps the literal token out
# of any log line.
set -euo pipefail
if [[ -z "${KAGGLE_API_TOKEN:-}" ]]; then
  if [[ -n "${KAGGLE_TOK_B64:-}" ]]; then
    export KAGGLE_API_TOKEN="$(printf '%s' "$KAGGLE_TOK_B64" | base64 -d)"
  fi
fi
export KAGGLE_USERNAME="${KAGGLE_USERNAME:-sonnguyen10}"
mkdir -p "${HOME}/.kaggle"
printf '%s' "${KAGGLE_API_TOKEN:-}" > "${HOME}/.kaggle/access_token"
chmod 600 "${HOME}/.kaggle/access_token"
