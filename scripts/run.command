#!/bin/zsh
set -eu
exec /bin/sh "${0:A:h}/conda_run.sh" -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517 --server.headless false
