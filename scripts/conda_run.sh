#!/bin/sh
# macOS Finder may start a .command file without the user's normal shell PATH.
set -eu
cd "$(dirname "$0")/.."
if [ "${CONDA_DEFAULT_ENV:-}" = commercial_credit_review ]; then
  exec "$CONDA_PREFIX/bin/python" "$@"
fi
for candidate in "${CONDA_EXE:-}" "$(command -v conda || true)" "$HOME/miniconda3/bin/conda" "$HOME/anaconda3/bin/conda" /opt/anaconda3/bin/conda; do
  if [ -x "$candidate" ]; then
    exec "$candidate" run --no-capture-output -n commercial_credit_review python "$@"
  fi
done
echo "Activate commercial_credit_review in Terminal. See README.md for initial setup." >&2
exit 1
