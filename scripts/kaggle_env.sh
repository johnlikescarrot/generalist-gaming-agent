#!/usr/bin/env bash
# Configure the Kaggle CLI from the repository Actions secret only.
set -euo pipefail
if [[ -z "${KAGGLE_API_TOKEN:-}" ]]; then
  echo "KAGGLE_API_TOKEN is required; configure it as a repository Actions secret." >&2
  exit 1
fi
if [[ "${KAGGLE_API_TOKEN}" != KGAT_* ]]; then
  echo "KAGGLE_API_TOKEN has an unexpected format; refusing Kaggle API access." >&2
  exit 1
fi
export KAGGLE_USERNAME="${KAGGLE_USERNAME:-sonnguyen10}"
mkdir -p "${HOME}/.kaggle"
printf '%s' "$KAGGLE_API_TOKEN" > "${HOME}/.kaggle/access_token"
chmod 600 "${HOME}/.kaggle/access_token"
