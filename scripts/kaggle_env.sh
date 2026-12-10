#!/usr/bin/env bash
# Configure Kaggle CLI authentication from the Actions secret only.
# Never accept credentials through dispatch inputs, encoded literals, or files in the repository.
set -euo pipefail

if [[ -z "${KAGGLE_API_TOKEN:-}" ]]; then
  echo "KAGGLE_API_TOKEN secret is not configured; refusing Kaggle API access." >&2
  return 1 2>/dev/null || exit 1
fi
if [[ "${KAGGLE_API_TOKEN}" != KGAT_* ]]; then
  echo "KAGGLE_API_TOKEN has an unexpected format; refusing Kaggle API access." >&2
  return 1 2>/dev/null || exit 1
fi

export KAGGLE_USERNAME="${KAGGLE_USERNAME:-sonnguyen10}"
mkdir -p "${HOME}/.kaggle"
printf '%s' "${KAGGLE_API_TOKEN}" > "${HOME}/.kaggle/access_token"
chmod 600 "${HOME}/.kaggle/access_token"
