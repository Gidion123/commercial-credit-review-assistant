#!/bin/zsh
set -eu
exec /bin/sh "${0:A:h}/conda_run.sh" -m uvicorn credit_review.api:app --app-dir src --host 127.0.0.1 --port 8017
