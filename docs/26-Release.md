# Commercial Credit Review Assistant 3.1

The unit of work is a facility review or a public filing. A signed fictional facility can support a covenant test. A filing can supply financial evidence and questions for the borrower. The two paths share a handoff format and have different standards of proof.

Version 3.1 adds [workstation uploads](28-Document-Upload.md) alongside the sample library. For new issuers, confirm reporting scope, annual columns and page references before calculating ratios. The optional agreement provides search leads. The diagram below describes the existing sample library.

## System design

```mermaid
flowchart TD
    UI[Streamlit case review] --> S{Review file}
    S -->|Synthetic| C[Select signed clause and accounts]
    S -->|Public filing| D[Verify PDF hash and reporting basis]
    C --> R[Rules and scope checks]
    C -->|Optional| Q[Local Qwen worker]
    Q --> V[Verify reference, operator and threshold]
    V -->|Unsupported| H[Hold for analyst review]
    V -->|Verified| R
    R -->|Missing or mismatched| H
    R -->|Matched| A[Decimal DSCR and separate stress test]
    D --> L[Native text, section headings and period columns]
    D -->|Optional| O[OCR candidates for manual review]
    L --> B[Financial and debt evidence]
    L --> K[Lexical retrieval and optional reranking]
    B --> F[Findings and document requests]
    K --> F
    O --> F
    A --> M[Review memo]
    H --> M
    F --> M
    M --> G[Section checks and analyst confirmation]
    G --> X[Plain text and JSON downloads]
```

[Streamlit](../apps/workflow_view.py) calls the [workflow service](../src/credit_review/workflow/case.py) directly. The [FastAPI interface](../src/credit_review/api.py) is a separate way to exercise the synthetic service. It is optional. The application does not depend on a running API server.

- **Source identity.** The [reader](../src/credit_review/workflow/reader.py) checks the downloaded bytes against the source register and checks currency, year and scale. An unavailable or changed file stops that review. A matching hash establishes file identity only.
- **Model isolation.** Qwen proposes a clause interpretation. The [verification logic](../src/credit_review/assistance.py) and [calculator](../src/credit_review/finance.py) remain separate. Public filing search suggestions and OCR candidates stay outside the contract calculation. The offline evaluation keys have no role in selecting an answer.
- **Review state.** Drafts live in the active session. Opening another case replaces the draft after a warning if the rate, manual amounts or comment changed. An early handoff offers the first missing section. Changing the scenario revokes confirmation. The paired downloads describe the same review and never grant approval.
- **Limits.** Visiting sections cannot prove that a person read them. There is no durable case store, authentication or approval workflow. Use public or fictional data only. A production design would need authorized data access, a signed agreement register, access controls, versioned evidence, audit retention and adjudication of disputed labels.

## Deployment profiles

| Profile | Included | Excluded |
|---|---|---|
| [Docker on port 8518](../compose.yaml) | Four synthetic facilities, local calculation, paired downloads and recorded results | Model workers, specialist workspaces and bundled filings |
| [Docker with filings](../compose.filings.yaml) | Same interface plus available public filings mounted read-only | Live inference and OCR |
| [Workstation on port 8517](../README.md#run-locally) | Full interface, specialist tools and optional local workers | Weights and PDFs must be restored separately |

Run from the repository root. For the smallest demonstration, start Docker Desktop or Docker Engine with Compose and run the following commands.

```bash
docker compose up --build --wait
curl --fail http://127.0.0.1:8518/_stcore/health
```

Open [Business demo](http://127.0.0.1:8518) from the sidebar. To add the public reports, use the Python environment from the [quick start](../README.md#run-locally). The source sites must be reachable on first download.

```bash
python scripts/fetch_filings.py --finance
python scripts/fetch_filings.py --debt
python scripts/fetch_filings.py --reliability
docker compose -f compose.yaml -f compose.filings.yaml up --build --wait
```

Stop either profile with `docker compose down`. The container runs as an unprivileged user with a read-only root filesystem, temporary storage and a loopback-only port. No registry push or hosted deployment is needed.

For live Qwen, activate `commercial_credit_review` and run `python scripts/setup_models.py --only qwen`. Restart the workstation application after setup. Open **ND-1**, **Terms**, then **Verify signed term**. Check for **Signed term verified** and record any fallback separately. The [replication guide](../RESEARCH.md) describes the separate MiniLM, Tesseract and document tools.

## How to reproduce the checks

Use the [project Conda environment](../README.md#python-workstation). Chrome is required for the browser tests. The first browser command targets the default Docker profile. The next two require their respective filing and model setups above.

```bash
conda activate commercial_credit_review
python -m pytest -q
python scripts/notebooks.py
python scripts/portfolio_browser.py --container
python scripts/portfolio_browser.py --container --filings
python scripts/portfolio_browser.py --model --filings
python scripts/rate_browser.py
```

The notebook runner clears outputs in memory before executing. It preserves the published notebook and re-scores saved predictions. Re-execution does not constitute fresh inference or a new blind evaluation. The [experiment guide](../RESEARCH.md#reproduce-and-test) covers the individual studies. Full browser regression uses `scripts/workflow_browser.py` and `scripts/reliability_browser.py` with their optional local resources installed.

## Case study walkthrough

Open [Portfolio research](http://127.0.0.1:8517/?start=research) to trace the sector calculation and switch between MP-1 and MP-2. The case study edition adds one Streamlit test to the original release. Its full local run passed 355 tests. The original test record below is retained for comparison.

## Public repository checks

The [analyst experience review](27-Analyst-Experience.md) covers the current one-basis-point controls, method selection, draft protection and browser results.

| Environment | Observed result |
|---|---|
| Apple silicon, Conda, Python 3.12 | 394 tests passed with `CHECK_VISION=1`, including 20 HTTP tests and six setup and interpreter checks. |
| Public files with an empty model cache and no issuer PDFs | 281 passed. The remaining 113 checks require local resources or explicit opt-in. Missing Qwen assets triggered the rules fallback. A missing filing stopped that review. |
| Fresh Jupyter kernel | The [eight-part analysis](../notebooks/credit_review.ipynb) completed with and without local assets. It scores recorded predictions. |
| New documents | [Upload study](28-Document-Upload.md) with ten financial statements, a malformed file and a simulated scan. |
| Chrome with live models | The browser tested four fictional facilities, verified a Qwen term, matched the two ND-1 downloads, checked SSIA balances and maturity retrieval, and exercised a 390 px viewport. |
| Specialist views | Hybrid search, reranking, Qwen and SmolLM2, lightweight OCR, and scan comparisons with PaddleOCR, Tesseract and Qwen3-VL passed their browser checks. |

The dependency installation used a new environment. Model setup reused the pinned Qwen and MiniLM weights from the local Hugging Face cache. Separate download checks retrieved both model configurations and the full document group into empty directories. The [setup script](../scripts/setup_models.py) verifies file digests before reporting success.

These are local checks on macOS. The earlier container test covered the lightweight demo. GitHub Actions runs separately on the remote repository. The original experiment timings describe their recorded environment and were not recomputed for this migration.

## Original verification record

| Test | Observation |
|---|---|
| Workstation with local resources | 354 Python tests passed with `CHECK_VISION=1`. The test client emitted a Starlette deprecation warning. |
| Unpacked source without private resources | 241 tests passed and 113 resource-dependent checks skipped. All 103 original working notebooks executed in a separate unpacked copy using the development environment. |
| [Full workflow](../reports/portfolio/regression.json) | Seven files and eleven additional views. The browser checked Qwen, MiniLM, Tesseract, invalid inputs, reconfirmation and mobile width. |
| [Issuer regression](../reports/portfolio/filings.json) | All 19 browser results matched the frozen release outputs, including the held amounts. This checks consistency with saved outputs. |
| [Workstation demo](../reports/portfolio/workstation.json) | The live model returned a verified term. The browser checked both downloads, four facilities, SSIA and a 390 px viewport. |
| [Base container](../reports/portfolio/container-offline.json) and [filings container](../reports/portfolio/container.json) | Both workflows completed without observed browser errors. The base run used no issuer PDFs. |

The browser observations are local automated walkthroughs. They do not measure analyst productivity or validate OCBC’s internal process. The [business study](01-Business-Understanding.md) defines how to measure quality, time and costs with reviewers.
