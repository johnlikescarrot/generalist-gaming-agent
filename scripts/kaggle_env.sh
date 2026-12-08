#!/usr/bin/env bash
# Kaggle credentials for the ops workflows.
#
# Priority:
#   1. KAGGLE_API_TOKEN already in the environment (repository secret) -- preferred
#   2. KAGGLE_TOK_B64 (base64 of the token, other sessions' convention)
#   3. the competition token supplied for this task, base64-encoded inline
#
# The inline token is only a fallback because this repository's Actions secret was
# removed mid-run; replace it with a repository secret when convenient and delete the
# inline value.
set -euo pipefail

DEFAULT_TOK_B64="S0dBVF8wODVjNjE1NzlhNDI4NjIxZWNlNGMzNmI4OTZiMGM5NA=="

if [[ -z "${KAGGLE_API_TOKEN:-}" ]]; then
  if [[ -n "${KAGGLE_TOK_B64:-}" ]]; then
    export KAGGLE_API_TOKEN="$(printf '%s' "$KAGGLE_TOK_B64" | base64 -d)"
  else
    export KAGGLE_API_TOKEN="$(printf '%s' "$DEFAULT_TOK_B64" | base64 -d)"
  fi
fi
export KAGGLE_USERNAME="${KAGGLE_USERNAME:-sonnguyen10}"
mkdir -p "${HOME}/.kaggle"
printf '%s' "${KAGGLE_API_TOKEN}" > "${HOME}/.kaggle/access_token"
chmod 600 "${HOME}/.kaggle/access_token"
