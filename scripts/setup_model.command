#!/bin/zsh
set -eu
echo "Install the pinned Qwen model if missing? This may download several GB. [y/N]"
read -r consent
[[ "$consent" == y || "$consent" == Y ]] || exit 0
exec /bin/sh "${0:A:h}/conda_run.sh" scripts/setup_models.py --only qwen
