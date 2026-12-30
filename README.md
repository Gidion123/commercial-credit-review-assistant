# Commercial Credit Review Assistant

**Gidion Depari** · [LinkedIn](https://www.linkedin.com/in/gidion2/) · [GitHub](https://github.com/Gidion123)

[![Python 3.12](docs/badges/python.svg)](#python-workstation)
[![Qwen3-VL 2B evaluation](docs/badges/qwen.svg)](#evaluation)
[![Docker](docs/badges/docker.svg)](#docker-demo)
[![Streamlit](docs/badges/streamlit.svg)](#inside-the-review)
[![FastAPI](docs/badges/fastapi.svg)](src/credit_review/api.py)
[![394 local tests passed](docs/badges/tests.svg)](docs/26-Release.md#public-repository-checks)

The same borrower can meet one bank’s debt coverage requirement and fall short at another. This Python and Streamlit application helps analysts check loan terms, verify figures from uploaded financial statements and export a review memo. Local Qwen can propose terms for verification or prioritize confirmed findings.

[Watch the 65-second demo](reports/portfolio/walkthrough.mp4) · [Upload a PDF](#upload-a-new-statement) · [System design](#system-design) · [Evaluation](#evaluation) · [Run locally](#run-locally)

## From OCBC Indonesia’s reports to a credit review

I started with OCBC Indonesia’s [financial statements](docs/01-Business-Understanding.md#1b-why-i-chose-commercial-credit-review). Trading accounted for **45.2% of the net increase in impaired loan balances** between June and September 2026. The reporting group changed during the quarter, so the figures alone cannot explain why balances rose.

A [public filing by Itama Ranoraya](docs/02-Data-Understanding.md) gave me a question I could test. Two lenders listed different minimum debt service coverage ratios (DSCR) on the same page. **What happens if an analyst finds the correct number under the wrong lender?**

I tested this with a fictional borrower, Meranti Packaging. It has IDR 1,200 million in cash available for debt service and IDR 1,000 million in scheduled principal and interest. Its DSCR is **1.20×** under both agreements.

| Agreement | Minimum DSCR | Headroom | Analyst follow-up |
|---|---:|---:|---|
| Delta Bank · MP-1 | 1.25× | −0.05× | Escalate the shortfall and check for a signed waiver. |
| Lake Bank · MP-2 | 1.10× | +0.10× | Continue the remaining checks. |

[![Meranti Packaging review for Delta Bank. The DSCR of 1.20× falls below the signed minimum of 1.25× and triggers escalation.](docs/images/meranti.png)](docs/images/meranti.png)

<details>
<summary><strong>Switch to Lake Bank and compare the result</strong></summary>

[![Lake Bank’s MP-2 agreement requires only 1.10×. The same 1.20× DSCR leaves positive headroom of 0.10×.](docs/images/switch.png)](docs/images/switch.png)

[Inspect both signed terms and the cash flows](data/demo.json)

</details>

This is an independent project based on public disclosures and fictional agreements. OCBC has not validated the workflow. The application uses no bank customer data and cannot approve credit or declare a default.

[Read the case study](docs/00-Case-Study.md) · [Explore the notebook](notebooks/credit_review.ipynb) · [View the slides](reports/portfolio/From-Filings-to-Credit-Review.pptx)

## Upload a new statement

On the [Python workstation](#python-workstation), you can review a company outside the sample library. In **Case review**, choose **Upload PDF**, select a public annual statement with two December year ends and click **Read statements**. Try [HOKI’s FY2025 financial statements](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/HOKI_Q4_2025.pdf). Uploads are disabled in the Docker demo.

| 1. Upload PDF | 2. Verify figures |
|:---:|:---:|
| [![Upload form with a financial statement, an optional loan agreement and the Read statements button.](docs/images/statement-upload.png)](docs/images/statement-upload.png) | [![The reader found seven of eight HOKI pairs and flagged missing operating cash flow for the analyst.](docs/images/statement-verification.png)](docs/images/statement-verification.png) |

The reader finds **7 of 8 pairs** for HOKI and flags operating cash flow for review. Check the company, scope, currency and units. Open **Inspect PDF pages and OCR**, verify both cash flows on PDF page **16** and enter them with the page number.

### 3. Review the findings

Operating cash flow swung from an IDR 65.9 billion outflow to an IDR 106.0 billion inflow, yet the net loss widened. **What drove the cash recovery, and can it last?** Ask for a working capital breakdown and a cash forecast before drawing conclusions about repayment capacity.

[![HOKI’s verified ratios and cash flow movements with source pages. Contract compliance remains withheld.](docs/images/upload.png)](docs/images/upload.png)

**How well did this work on new issuers?** Across three filings, recall rose from **58.3% to 83.3%**. A match required both signed amounts and the correct PDF page.

| Reader | Correct pairs | Missing pairs |
|---|---:|---:|
| Strict column matching | 14 of 24 | 10 |
| Adaptive reading | 20 of 24 | 4 |

All 20 pairs the adaptive reader returned matched the reference. Each filing still had at least one omission. The median benchmark took **817 ms** per document for both readers combined, excluding upload, display and optional model inference. [See the evaluation and missing figures](docs/28-Document-Upload.md).

## Inside the review

For the fictional **ND-1** facility, a 48 basis point increase puts coverage exactly at the 1.250× minimum. At 50 basis points, projected coverage falls to 1.248×. The analyst should request an updated cash forecast. The current finding stays unchanged.

Try **Scenario → Test limit (+48 bp)**, then press the right arrow on the slider. At +49 bp the borrower can still make the scheduled payments, but falls IDR 1.25 million short of the covenant requirement. The slider changes the assumed loan rate, independently of BI-Rate. [See the calculations and browser tests](docs/27-Analyst-Experience.md).

| Check the signed term | Test a rate increase |
|:---:|:---:|
| [![The verifier confirms Qwen’s proposed source, comparison and 1.25× threshold for ND-1.](docs/images/terms.png)](docs/images/terms.png) | [![A 50 basis point increase produces a projected shortfall of IDR 2.5 million against the covenant.](docs/images/scenario.png)](docs/images/scenario.png) |

<details>
<summary><strong>Inspect the confirmed memo and paired downloads</strong></summary>

[![The ND-1 memo separates current compliance from projected sensitivity and provides plain text and JSON downloads.](docs/images/memo.png)](docs/images/memo.png)

Changing the scenario invalidates the previous confirmation. The analyst must review the updated finding before exporting again.

</details>

<details>
<summary><strong>Trace two bank balances in a real public filing</strong></summary>

In SSIA’s FY2025 statement, two rows on PDF page 12 carry the label “Bank”. The section headings distinguish the current and non-current portions. A reviewer still needs the signed payment schedule to establish repayment obligations.

[![SSIA financials showing five debt categories, source headings and original PDF page references.](docs/images/balances.png)](docs/images/balances.png)

</details>

## System design

Streamlit calls the Python workflow directly. The selected source determines which conclusions the application can support.

```mermaid
flowchart TD
    UI["Streamlit case review"] --> W["Python review workflow"]
    W --> S["Fictional agreement"]
    W --> P["Registered public PDF"]
    W --> U["New PDF on workstation"]
    U --> B["Check pages, scope and paired amounts"]
    B --> F
    S --> C["Match borrower, lender, facility and date"]
    C --> R["Rules and evidence checks"]
    C -. Optional .-> Q["Local Qwen worker"]
    Q -->|Proposed term| R
    R -->|Matched evidence| D["Decimal ratios and rate sensitivity"]
    R -->|Insufficient evidence| H["Request records or escalate"]
    P --> V["Verify file hash, period and units"]
    V --> T["Read tables and rank source pages"]
    T --> F["Financial findings and evidence requests"]
    D --> M["Draft review memo"]
    H --> M
    F --> M
    M --> A["Analyst confirmation"]
    A --> E["Text and JSON exports"]
```

- **Agreements.** The [selection logic](src/credit_review/baseline.py) identifies the applicable clause before Qwen receives the text. The [verifier](src/credit_review/policy.py) checks the reference, operator and limit. The [calculator](src/credit_review/finance.py) compares values before rounding. SC-1 withholds coverage when the accounts cover the group but the covenant applies to one company.
- **Public filings.** The [document reader](src/credit_review/workflow/reader.py) reconciles financial statements with debt notes. It uses native PDF text and section headings. Optional OCR and semantic search provide leads for human inspection. A public disclosure alone cannot establish compliance with a signed agreement.
- **Uploaded statements.** A [separate reader](src/credit_review/intake/extract.py) locates annual tables without issuer registration. The analyst checks each pair in the [verification screen](apps/intake_view.py). OCR and agreement search provide leads. Local Qwen can prioritize confirmed trends. Only explicit assumptions enter the scenario, and compliance stays withheld.
- **Handoff.** The [workflow](src/credit_review/workflow/case.py) keeps review state in the active session. The [interface](apps/workflow_view.py) checks that the analyst visited each section and confirmed the evidence before export.

[Detailed architecture and deployment](docs/26-Release.md) · [Document layout](docs/18-Layout-Review.md) · [OCR experiments](docs/20-Scan-Robustness.md) · [Debt analysis](docs/23-Debt-and-Repayment.md)

## Evaluation

### Does the model improve the analyst’s next action?

I kept **Qwen3-VL-2B-Instruct** optional. The [local worker](lab/live_worker.py) reads the selected clause as text. On 30 fresh synthetic cases, two retries with a different prompt recovered one additional correct action. The rules baseline still handled one more case correctly than the verified model workflow.

| Method on the same 30 cases | Exact term extraction | Correct actions | Held for manual review |
|---|---:|---:|---:|
| Rules baseline | — | 26/30 | — |
| [Qwen, E5 prompt](reports/fresh-E5-extended.json) | 27/30 | 24/30 | 6 |
| [Qwen, E5 with optional E6 retry](reports/fresh-Auto-extended.json) | 28/30 | 25/30 | 5 |

Exact extraction requires the source reference, comparison operator and limit to match. A correct action also requires verification. Four clauses used wording the verifier could not parse. Three of those model extractions were correct.

- **Escalations.** The system verified 10 of 12 expected escalations. Two of the 10 cases flagged as critical required manual review.
- **Latency.** Local worker time was 2.52 seconds at the median and 5.41 seconds at p95, including retries. This excludes the analyst’s time.

[Prompt design, errors and timing](docs/14-Live-LLM.md) · [Evaluation criteria](docs/09-Evaluation-Design.md)

### Do improvements carry over to unfamiliar filings?

| Task | Result | Design decision |
|---|---|---|
| [Recover bank and lease balances](docs/25-Reliability.md#experiment-results) | The first blind test tied at 8/12. The next group improved from 7/11 to 8/11 on one issuer. The final new group tied at 12/15. | Keep unresolved amounts visible for manual review. |
| [Find maturity pages](reports/reliability/retrieval_metrics.json) | Lexical search ranked the right page first in 11/13 cases. Adding MiniLM achieved 10/13. Both found all 13 within three results. | Show three candidates and keep lexical ranking as the default. |

[![AI evaluation screen showing three issuer tests for debt balances and a separate maturity page ranking comparison.](docs/images/results.png)](docs/images/results.png)

The [53/58 result](reports/reliability/release_metrics.json) comes from replaying 19 known reports after repairs. The same researcher developed the changes and transcribed the reference values. Independent labelling and a timed analyst study are still needed to measure business impact.

## Run locally

Clone the repository and run the commands below from its root. Use the URL from **Code → HTTPS** if you are working from a fork.

```bash
git clone https://github.com/Gidion123/commercial-credit-review-assistant.git
cd commercial-credit-review-assistant
```

Choose **Docker** for a short business walkthrough or **Conda** for live local inference and development. All four fictional facilities work without an API key, weights or issuer PDFs.

### Docker demo

```bash
docker compose up --build --wait
```

Open the [guided case study on port 8518](http://127.0.0.1:8518/?start=research). Follow **Bank → Problem → Review** and switch between MP-1 and MP-2. The demo runs the rules and displays recorded AI experiments. Stop it with `docker compose down`.

### Python workstation

The [Conda environment](environment.yml) includes Python 3.12, Streamlit, FastAPI, PyTorch, Transformers, OCR, notebook and test dependencies. The model workers run in separate processes using the same Python executable. This setup was tested on Apple silicon. Have Conda and `curl` available in your terminal.

**First run** — install dependencies once, then start Streamlit. This path works before downloading any model weights.

```bash
conda env create -f environment.yml
conda activate commercial_credit_review
python -m pip check
python -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517
```

Open the [guided walkthrough](http://127.0.0.1:8517/?start=research). In **Business demo**, select **Open ND-1**. Visit **Financials**, **Terms**, **Scenario** and **Handoff**. Confirm the evidence before downloading the text memo and JSON record. Switching cases discards the current draft.

**Enable local AI** — stop Streamlit with Ctrl+C. In the same activated terminal, run the [model installer](scripts/setup_models.py). The first setup needs network access and several GB of disk space. It reuses existing files and verifies them against recorded SHA-256 digests.

```bash
python scripts/setup_models.py
python scripts/setup_models.py --check
python scripts/fetch_filings.py --reliability SSIA
python -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517
```

Use **ND-1 → Terms → Verify signed term**. Leave **Auto** selected. Look for **Signed term verified**. Under **Advanced settings**, you can test **Standard reading** (E5) or **Check units and limits** (E6) separately. A rules fallback means the model reading was unavailable or rejected. For a public statement, open **SSIA → Financials → Check bank and lease balances**. The [deployment guide](docs/26-Release.md#deployment-profiles) covers all 46 registered statements and read-only Docker mounts.

<details>
<summary><strong>Download only selected models, restart the app or run FastAPI</strong></summary>

| Command | Assets |
|---|---|
| `python scripts/setup_models.py --only qwen` | Qwen3-VL-2B for signed clauses and scanned cell pairs |
| `python scripts/setup_models.py --only search` | Multilingual MiniLM, cross-encoder, SmolLM2 and Tesseract language files |
| `python scripts/setup_models.py --only documents` | Table Transformer, PaddleOCR recognition and Tesseract language files |

Add `--check` to verify a selection offline. Qwen and MiniLM use the Hugging Face cache. Other assets live under `.local-models/`. Filings are downloaded separately under `.local-pdfs/`. For an end-to-end comparison across readers, install all groups. See the [research guide](RESEARCH.md#run-locally) for the PDF collections and troubleshooting.

**Later sessions** — activate the existing environment from the repository root and start the app. You only need to rerun setup when the asset list changes or files are missing.

```bash
conda activate commercial_credit_review
python -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517
```

**FastAPI.** The separate API runs the rules for predefined synthetic cases. Launch it and open the [interactive schema](http://127.0.0.1:8017/docs).

```bash
python -m uvicorn credit_review.api:app --app-dir src --host 127.0.0.1 --port 8017
```

Try a 50 bp shock in a second terminal. The response keeps the current result separate from the projected shortfall.

```bash
curl -fsS http://127.0.0.1:8017/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"case":"A","facility":"ND-1","bp":50}'
```

For ND-1, enter `bp` as a whole number from 0 through 100. Omit it for other facilities. The API returns HTTP 422 for incompatible selections.

</details>

## Reproduce the checks

From the repository root, activate the same environment for tests and the notebook. In VS Code, choose the Python interpreter named `commercial_credit_review` as the notebook kernel.

```bash
conda activate commercial_credit_review
python -m pytest -q
python scripts/notebooks.py
```

A clean checkout skips tests that require local PDFs, models or OCR assets. The [research notebook](notebooks/credit_review.ipynb) reruns the sector analysis, tests agreement selection and scores saved predictions without model downloads. The private synthetic holdout packets and their answer keys are excluded, so a fresh checkout can inspect the saved scores but cannot repeat that entire benchmark.

With Streamlit running on port 8517 and Google Chrome installed, run `python scripts/portfolio_browser.py` to test the synthetic walkthrough and both downloads. After full setup, add `--model --filings` to verify live Qwen and SSIA. The script saves your run in `results/portfolio/`.

| To investigate | Start here |
|---|---|
| How the sector comparison was calculated | [Source data](data/research/sectors.csv) · [Analysis notebook](notebooks/credit_review.ipynb) |
| How the experiments evolved | [Experiment history](RESEARCH.md#explore-in-order) · [Model workers](lab) · [Recorded results](reports) |
| How the application is tested | [Tests](tests) · [Browser results](reports/portfolio) · [CI workflow](.github/workflows/tests.yml) |

[Developer guide](docs/Maintenance.md) · [All research questions](docs/Experiment-Log.md)

For questions or reproducible issues, contact [Gidion Depari on LinkedIn](https://www.linkedin.com/in/gidion2/). Include the case ID and the step that failed. Use public or fictional information only.
