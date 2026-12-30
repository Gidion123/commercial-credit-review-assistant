FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/workspace/src STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m reviewer
COPY src/ src/
COPY apps/ apps/
COPY .streamlit/config.toml .streamlit/
COPY data/reliability/ data/reliability/
COPY reports/reliability/ reports/reliability/
COPY data/debt/ data/debt/
COPY reports/debt/ reports/debt/
COPY data/finance/ data/finance/
COPY reports/finance/ reports/finance/
COPY data/auto/ data/auto/
COPY reports/auto/ reports/auto/
COPY data/scan/ data/scan/
COPY reports/scan/ reports/scan/
COPY data/advanced/ data/advanced/
COPY reports/advanced/ reports/advanced/
COPY data/layout/ data/layout/
COPY reports/layout/ reports/layout/
COPY data/scope/ data/scope/
COPY reports/scope/fresh_scores.json reports/scope/
COPY data/hybrid/ data/hybrid/
COPY reports/hybrid/scorecard.json reports/hybrid/
COPY data/demo.json data/
COPY data/research/sectors.csv data/research/
COPY data/filings/manifest.json data/filings/
COPY reports/filings/scorecard.json reports/filings/
COPY reports/*.json reports/
COPY reports/figures/sector-context.png reports/figures/
ENV REVIEW_PROFILE=demo
USER reviewer
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','10000')+'/_stcore/health')"
CMD ["sh","-c","exec streamlit run apps/streamlit_app.py --server.address 0.0.0.0 --server.port ${PORT:-10000} --server.fileWatcherType none"]
