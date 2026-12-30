# Research and replication guide

Start with [Which loan agreement governs the review?](notebooks/credit_review.ipynb). It takes one borrower from the business question to a review memo. The same Python functions serve the notebook and Streamlit.

## Explore in order

1. **Define the problem.** Reconcile the [six sectors](data/research/sectors.csv) against [OCBC Indonesia’s public statements](docs/01-Business-Understanding.md). Change the comparison quarter before interpreting the result.
2. **Challenge the baseline.** Compare a first-match rule with facility-specific selection. Try a rate shock and a reversed comparison sign.
3. **Read the AI evidence.** Compare the first response with a retry. Check refusal counts alongside accuracy. Inspect retrieval and OCR results separately.
4. **Check transfer and handoff.** Rescore saved predictions against issuer references, isolate the source of the gain and inspect the memo sent to the reviewer.
5. **Test new uploads.** Compare [strict and adaptive reading](docs/28-Document-Upload.md) on new PDF revisions. Check the missed rows and inspect both the original suggestions and the verified export.

The notebook reruns calculations and uses saved model observations. It requires no local filings or weights. Opening an answer key turns a test set into a regression set. A new generalization claim needs new issuers and predictions saved before reference review.

### Research history

The [study log](docs/Experiment-Log.md) preserves the original questions and sequence. The numbered studies were working notebooks. The public notebook brings the key comparisons together, while the reports retain the detailed observations.

| Studies | Method and findings | Saved evidence |
|---|---|---|
| [00–04](docs/Experiment-Log.md#study-00) | [Business context, extraction and review actions](docs/14-Live-LLM.md) | [Results](reports/fresh-Auto-extended.json) |
| [05–09](docs/Experiment-Log.md#study-05) | [Public filings](docs/15-Document-Intelligence.md) | [Results](reports/filings) |
| [10–17](docs/Experiment-Log.md#study-10) | [Search, reranking and OCR](docs/16-Hybrid-Retrieval.md) | [Results](reports/hybrid) |
| [18–29](docs/Experiment-Log.md#study-18) | [Borrower and lender identification](docs/17-Entity-Checks.md) | [Results](reports/scope) |
| [30–37](docs/Experiment-Log.md#study-30) | [Page layout and facility boundaries](docs/18-Layout-Review.md) | [Results](reports/layout) |
| [38–49](docs/Experiment-Log.md#study-38) | [Statement structure](docs/19-Advanced-Document-Intelligence.md) | [Results](reports/advanced) |
| [50–56](docs/Experiment-Log.md#study-50) | [Scans and numerical accuracy](docs/20-Scan-Robustness.md) | [Results](reports/scan) |
| [57–63](docs/Experiment-Log.md#study-57) | [Full-report discovery](docs/21-Automated-Statements.md) | [Results](reports/auto) |
| [64–72](docs/Experiment-Log.md#study-64) | [Financial analysis](docs/22-Financial-Credit-Engine.md) | [Results](reports/finance) |
| [73–85](docs/Experiment-Log.md#study-73) | [Debt and repayment capacity](docs/23-Debt-and-Repayment.md) | [Results](reports/debt) |
| [86](docs/Experiment-Log.md#study-86) | [Analyst workflow](docs/24-Integrated-Review.md) | [Results](reports/workflow) |
| [87–102](docs/Experiment-Log.md#study-87) | [Issuer transfer and reliability](docs/25-Reliability.md) | [Results](reports/reliability) |

## Run locally

Start with the [Conda instructions](README.md#python-workstation) in the README. Run each command from the repository root with `commercial_credit_review` active. The service, notebook and workers share Python 3.12. Each model still runs in its own process when requested.

```bash
conda activate commercial_credit_review
python scripts/setup_models.py
python scripts/setup_models.py --check
```

The installer pins [Qwen and MiniLM](data/models.json), [retrieval and OCR files](data/hybrid/assets.json), [Table Transformer](data/advanced/model.json) and [PaddleOCR](data/scan/paddle.json). The check reads files locally. If a hash differs, inspect the changed revision before replacing it. For a missing file, rerun setup with network access. If installation of `tesserocr` requires a source build on your platform, install Tesseract and its development headers first.

### Public filing collections

The repository excludes PDFs. For the guided example, use `python scripts/fetch_filings.py --reliability SSIA`. For the optional full suite, restore every collection below. Existing files are verified and reused. An issuer may remove or replace a filing. Keep the original hash and use the recorded results if that revision is unavailable.

```bash
python scripts/fetch_filings.py
for group in hybrid scope layout advanced scan auto finance debt reliability; do
  python scripts/fetch_filings.py --"$group" || break
done
```

### Debt review

The [debt reader](docs/23-Debt-and-Repayment.md) uses native PDF text by default. Install the search group for the optional MiniLM comparison and the documents group for scanned pages.

### Add full-report discovery

Use the `--auto` collection and the search group. Turn off **Use multilingual MiniLM** to compare the native baseline. The [two scorecards](reports/auto/) preserve the original runs.

### Add Scan lab

The `--scan` collection contains five reports. The [scan comparison](docs/20-Scan-Robustness.md) uses Tesseract, PaddleOCR and Qwen. Install both the documents and Qwen groups to compare all three readers.

### Add Document AI

Use the `--advanced` collection with the documents group for table structure. The local clause reader requires Qwen. The [recorded results](reports/advanced/scorecard.json) work without weights.

### Add layout review, entity checks, hybrid search and OCR

Restore `--hybrid`, `--scope` and `--layout` for these studies. The first hybrid search builds a local document index. Inspect the [review worksheet](data/hybrid/review_template.csv) before opening the labels.

```bash
python -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517
```

Open [Case review](http://127.0.0.1:8517). On macOS, [run.command](scripts/run.command) also starts the app. To serve the optional API separately, run the following in another terminal.

```bash
python -m uvicorn credit_review.api:app --app-dir src --host 127.0.0.1 --port 8017
curl -s http://127.0.0.1:8017/api/analyze -H 'Content-Type: application/json' \
  -d '{"case":"B","facility":"MP-2","bp":0,"mode":"rules"}'
```

[Interactive API schema](http://127.0.0.1:8017/docs) · [Health](http://127.0.0.1:8017/health) · [Readiness](http://127.0.0.1:8017/ready)

## Reproduce and test

```bash
conda activate commercial_credit_review
python -m pytest -q
python scripts/notebooks.py
```

### Optional experiments

After restoring all models and PDF collections, run `CHECK_VISION=1 python -m pytest -q` for the local suite. For the guided browser test, start the server on port 8517 and run `python scripts/portfolio_browser.py --model --filings` in another activated terminal.

Run benchmark and browser scripts in a separate working copy. Some historical scripts write to the original report paths. The specialist tests require the corresponding assets above. The [maintenance guide](docs/Maintenance.md) explains how to preserve the recorded evidence.

```bash
python scripts/benchmark.py
# With Streamlit running on 8517 and Google Chrome installed
python scripts/browser_test.py
python scripts/workflow_latency.py
# With the local model available
python scripts/live_browser.py
python scripts/pdf_browser.py
python scripts/pdf_scorecard.py
PYTHONPATH=src python -m scripts.hybrid_scorecard
python scripts/hybrid_browser.py
python scripts/scope_browser.py
python scripts/layout_browser.py
python scripts/advanced_browser.py
python scripts/scan_browser.py
python scripts/statement_browser.py
python scripts/finance_browser.py
python scripts/debt_browser.py
python scripts/workflow_browser.py
python scripts/reliability_browser.py
```

The lightweight container serves the rules preview and recorded analytics. Source PDFs and model weights are excluded. Mount the verified .local-pdfs directory read-only at /workspace/.local-pdfs to view evidence in Docker. Local model inference is available in the macOS setup above.

```bash
docker build -t commercial-credit-review:local .
docker run --rm -p 127.0.0.1:8518:10000 commercial-credit-review:local
```

For the three development examples, run `PYTHONPATH=src python -m lab.replay` with the Qwen assets installed. The [experimental protocol](docs/07-Experiment.md) describes the original measurements.

The public tree includes development packets, predictions, aggregate metrics and selected regression checks. The reserved cases and answer key remain outside it. The aggregate confusion matrix can be recalculated without that material. A new blinded review requires a new independent set. No timing study with bankers, production integration, regulatory approval or credit-loss impact is claimed.
