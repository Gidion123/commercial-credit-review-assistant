# System boundaries · Steps 13–14

For the current architecture, see the [integrated system design](26-Release.md). This page describes the original experiment.

> [Version 1.3](15-Document-Intelligence.md) adds a separate PDF evidence tab. The earlier synthetic review and release decisions below retain their original scope.

The unit of work in this prototype is one target obligation for a selected facility, at a stated date. A complete review of multiple obligations would require aggregation before release. The model processes short, pre-segmented clauses. It cannot approve, contact customers or update a bank record.

```mermaid
flowchart LR
  S[Public filings] --> R[Research register]
  R --> P[Original synthetic packets]
  P --> D[Three demo packets]
  P --> E[Offline experiment]
  K[Private key] --> V[Scoring only]
  E --> A[Rules]
  E --> B[Local Qwen proposal]
  A --> C[Evidence checks]
  B --> C
  C --> F[Decimal calculator]
  F --> H[Action and separate rate test]
  H --> V
  U[Browser] --> ST[Streamlit]
  ST -->|Verify signed term| B
  ST --> W[Shared selection service]
  API[Optional FastAPI] --> W
  D --> W
  W --> A
  H --> U
```

The browser selects a case, permitted facility, rate shock and mode. The API owns the facts and rejects free text. In the offline experiment each extractor sees the same agreement evidence. A candidate supplies a source, comparator and threshold. The selected source supplies the metric, formula, borrower and unit. An unsupported candidate counts as a failed attempt, even if a fallback later works.

The analyst must distinguish a missing record from an unavailable service. Only a verified method may produce a displayed action. Record timing, status and mode without copying documents into logs. The private evaluation key belongs outside the project tree. The local demo offers supervised extraction. Expansion to bank workflows requires evidence of incremental value.

The service and local model workers share the Python 3.12 Conda environment. Workers start on demand as separate processes. The original text benchmark used Python 3.11 for inference. A preliminary model smoke run preceded the formal sequence and was stopped. Its outputs were quarantined and excluded from the comparison.

## Implemented interfaces

Streamlit and FastAPI are sibling entry points using the same typed selection service. The browser does not have to start two servers. [Live extraction](14-Live-LLM.md) runs on demand through a locked offline subprocess. Streamlit retains only the current selection’s trace. FastAPI and the lightweight container stay deterministic. The runtime image carries aggregate metrics and the three demo packets. It excludes development prompts, model weights, public issuer PDFs and private labels.

| Module | Contract |
|---|---|
| service | Restrict case, facility, mode and shock combinations and load the approved packet. |
| baseline | Select the governing record as of the review, then parse a controlled comparison phrase. |
| policy | Reconcile a proposed citation and ensure the amount belongs to the right entity and date. |
| finance | Check denominators, scale, comparison precision, projected debt service and margin. |
| presentation | Produce a portable analyst note and label the evidence sources. |
| api | Reject oversized or invalid input and expose health, readiness, analysis and the API schema. |

The first version assumes one governing test per facility and pre-labelled source headers. A production system would need authenticated access, audit retention, real document ingestion, multiple obligation aggregation, authorized reviewer feedback, independent testing and live monitoring. The demonstration has none of those permissions.

## v1.4 · Public filing search

Streamlit reads only the selected issuer snapshot and question. PDFium verifies the text source through the manifest hash at ingestion. A separate offline Python worker builds BM25 and multilingual vector indexes and merges ranks. A cross-encoder compares passages from the top eight pages. The analyst selects the ranking and physical page. The worker can then generate a JSON proposal or select a phrase. Decimal normalization, metric checks and cross-page comparison support manual review. Optional Tesseract OCR reads the rendered page outside the retrieval path.

The [experiment report](16-Hybrid-Retrieval.md) explains why the search output cannot populate the credit decision. Reference labels live in offline evaluation files. Only a summary scorecard reaches the evaluation tab. The synthetic review API remains separate.

## v1.5 · Entity check

```mermaid
flowchart TD
    A[Selected issuer PDF and SHA-256] --> B[PDFium text with physical pages]
    B --> C[Extract numeric phrases and candidate scope]
    D[Borrower and lender roster] --> C
    C --> E{Unambiguous limit in scope?}
    E -->|No| F[Hold and inspect sources]
    E -->|Yes| G[Qwen chooses a metric ID]
    G --> H{Label, value, direction and facility checks}
    H -->|Fail| F
    H -->|Pass| I[Provisional evidence and source links]
    A --> J[Optional page render at 120 dpi]
    J --> K[Tesseract Indonesian and English]
    K --> L[Separate scope checks and Qwen if eligible]
    L --> M[Compare page, direction and decimal]
    I --> M
    M --> N[Analyst verifies the original agreement]
```

The model worker accepts a small list of scoped phrases. The Streamlit process retains the source pages, the deterministic parser and the verification logic. The record of the earlier hybrid experiment stays separate. The [scope study](17-Entity-Checks.md) distinguishes first-pass blind results from the post-test syndication safeguard.

## v1.6 · Layout review

```mermaid
flowchart TD
    A[Verified filing and request roster] --> B[Screen text and include the prior page]
    B --> C[Reconstruct positioned words and lines]
    C --> D[Separate language lanes and section headings]
    C --> E[Align table headers, rows, years and merged cells]
    D --> F[Bind creditor, borrower and agreement evidence]
    E --> F
    F --> G{Unique supported candidate?}
    G -->|No| H[Hold for review]
    G -->|Yes| I[Local Qwen selects metric slot]
    I --> J{Requested metric matches?}
    J -->|No| H
    J -->|Yes| K[Render source regions and provisional evidence JSON]
    C --> L[Table inspector with ambiguous rows withheld]
```

The [layout study](18-Layout-Review.md) documents the reference corrections and model comparison. The native text path uses PDFium under a shared lock. It never sends PDF images to the model. The reader displays a potential link between separate schedules with a warning. Qwen cannot create an agreement number, change a threshold, select a reporting period or update the review desk. The worker receives only short phrases and a scoped question.

## v1.7 · Document AI

```mermaid
flowchart TD
    A[Verified local filing] --> B[Registered statement pages and dates]
    B --> C[PDFium native positions]
    B --> D[Page raster at 145 DPI]
    D --> E[Table Transformer row and column predictions]
    B --> F[Tesseract words at 260 DPI]
    E --> G[Check amount columns and row spans]
    F --> G
    G --> H{Native layer available?}
    H -->|No| I[Read individual cells at three scales]
    H -->|Yes| J[Compare native and visual pairs]
    C --> J
    I --> K[Require two matching OCR pairs]
    K --> L[Check both reporting periods]
    J --> L
    L --> M{All rows and both identities valid?}
    M -->|Yes| N[Display indicative ratio and source highlights]
    M -->|No| O[Hold ratio and show source]
    A --> P[Separate loan-note request]
    P --> Q[Track lender and numbered facility in a language column]
    Q --> R{Unambiguous evidence?}
    R -->|Yes| S[Local Qwen metric selection and validation]
    R -->|No| T[Request manual review]
    S --> U[Show disclosure and agreement evidence or hold]
```

The Streamlit process reads registered requests, public source metadata and aggregate metrics. The vision worker runs once per requested statement bundle with locally verified weights. PDFium work in the app is serialized. The separate Qwen worker receives scoped text phrases and a metric question. No statement value can populate the synthetic decision desk. The [evaluation report](19-Advanced-Document-Intelligence.md) gives the original and repaired results and the supported input formats.

## v1.8 · Two-year scan verification

```mermaid
flowchart TD
    A[Registered report and row] --> B[Verify PDF hash and image-only page]
    B --> C[Render with PDFium under a lock]
    C --> D[Two manually selected year cells]
    D --> E[PaddleOCR raw cells]
    D --> F[Tesseract trimmed cells]
    E --> G[Parse signed IDR pairs]
    F --> G
    G -->|Agreement| H[Show provisional pair]
    G -->|Both incomplete| I[Manual hold]
    G -->|One possible deciding vote| J[Qwen3-VL image worker]
    D -->|Full comparison| J
    J --> K[Require two matching complete pairs]
    K --> H
    K --> I
    H --> L[Optional signed subtotal check]
    I --> M[Evidence JSON]
    H --> M
    L --> M
```

The [scan module](../src/credit_review/scan/review.py) uses public source hashes, page numbers, row labels, dates and cell coordinates. Reference amounts are kept in the evaluation files. The [worker](../lab/scan_worker.py) receives an ID and a PNG over a local pipe. Only the pixels and the fixed transcription instruction enter the model. The Streamlit process keeps the worker alive and serializes requests. A changed source, unavailable worker or timeout interrupts the review. A matching pair stays outside the covenant engine.

The optional [subtotal check](../src/credit_review/scan/reconcile.py) reruns the required rows in fast mode. Every component and the printed total must be present for both years. Signed decimal differences are preserved. No amount is inferred by subtracting other rows. See [evaluation and limitations](20-Scan-Robustness.md).

## v1.9 · Full-report discovery

```mermaid
flowchart TD
    A[Public filing and digest] --> B[PDFium page inventory]
    B --> C[Title and numeric candidates]
    C --> D[Optional bilingual MiniLM ranking]
    C --> E[Layout-only comparison]
    D --> F[Contiguous statement group]
    E --> F
    F --> G[Year and unit anchors]
    G --> H[Ordered row pairs and source bounds]
    H --> I[Scope, period and balance checks]
    I -->|Clear| J[Indicative current ratios]
    I -->|Conflict or missing input| K[Hold and explain]
    J --> L[Review screen and JSON evidence]
    K --> L
```

The [application entry point](../src/credit_review/auto/review.py) accepts a registered report, its original bytes and an optional local worker. SHA-256 verification happens before parsing. Page counts in the catalog serve the menu. The selector never receives expected pages, year labels, coordinates, target amounts or evaluation traces. PDFium access is serialized. Extracted page text stays in memory. The [worker](../lab/statement_worker.py) receives shortened candidate text over an offline pipe and returns similarity margins. The app shows the search time, model time and overall time independently.

The [decoder](../src/credit_review/auto/decode.py) groups text by physical line, derives column positions from the years and preserves source boxes. A preview compensates for displaced PDF crop origins. Mayora is a regression case for this transformation. Provisional totals remain visible when a review is held. The ratio requires a coherent reporting basis, consolidated scope, no date conflicts, five unique rows, balanced figures and plausible subtotals. An extra funding category triggers review even if including it makes the equation balance. The [release study](21-Automated-Statements.md) explains why grouping alone remains a useful comparator.

## Financial analysis in v2.0

The new tab runs locally in Streamlit. Its [implementation](../src/credit_review/credit_analysis) is separate from the synthetic contract rules and from the read-only FastAPI endpoints.

```mermaid
flowchart TD
    M[Registered issuer and digest] --> F[Local PDF]
    F --> L[Find consolidated statement pages]
    L --> R[Align signed values with period columns]
    R --> G{Consistent reporting basis?}
    G -->|No| H[Hold for manual review]
    G -->|Yes| E[Evidence rows and coordinates]
    E --> A[Reconcile cash and earnings]
    E --> P[Source image preview]
    A --> V[Historical indicators and warnings]
    A --> C[Approved trend sentences]
    C --> Q[Local Qwen returns evidence IDs]
    Q --> T[Validate permutation and prioritize declines]
    T --> N[Render cited memo and pending checks]
    I[Analyst assumptions] --> S[Decimal scenario calculation]
    E --> S
    V --> J[Review evidence JSON]
    S --> J
    N --> J
```

- The manifest supplies file identity and display metadata. Neither page labels nor gold amounts enter extraction. The locator scans the text layer. The reader retains page coordinates and compares reporting bases across the selected pages.
- A missing result or failed tie-out remains visible. A scenario can still be explored under a manual review warning. It cannot change the evidence or supply missing historical values.
- The worker receives only the available evidence sentences. It cannot call tools or modify statement values. Output validation checks a complete permutation, then applies the priority rule. An invalid response falls back to the template. If the model is unavailable the app reports that condition and keeps the non-model views usable.
- Streamlit stores the review, assumptions and memo in the session. Switching issuer clears them. The source file is checked again before rendering evidence. The app downloads a Markdown memo and a separate JSON evidence file with scenario provenance.
- [Evaluation and limitations](22-Financial-Credit-Engine.md) cover issuer splits, negative controls, latency and the remaining generalization gap.

## Debt review in v2.1

[Debt review modules](../src/credit_review/debt) reuse the annual statement locator, row geometry, the offline model process and the original PDF evidence renderer.

```mermaid
flowchart LR
    PDF[Registered PDF and SHA-256] --> S[Consolidated statement rows]
    PDF --> R[Rank note pages by terms]
    R --> M[Optional MiniLM comparison]
    R --> N[First five lexical candidates]
    S --> B[Check units, signs and period]
    N --> T[Validate first-year buckets and totals]
    N --> F[Locate rate split and expense details]
    B --> X[Review carrying amounts]
    T --> X
    F --> X
    X --> V[Statement and note evidence]
    X --> A[Full repricing illustration]
    I[Separate analyst assumptions] --> H[Hypothetical coverage]
    B --> H
    PDF --> O[Manual page selection and Tesseract]
    O --> U[Review-only text]
    V --> J[JSON evidence download]
    A --> J
    H --> J
```

The MiniLM comparison cannot write a number to the ledger. Tesseract results remain outside calculations. The optional reconciliation replaces an incomplete bank subtotal only if the carrying column, lease balance, short-term balance and rate split tie out. Principal and cash available for debt service always require analyst input. The browser clears scenario state on issuer change. See the [evaluation record](23-Debt-and-Repayment.md).

## Integrated review in v2.2

The Streamlit entry point routes one session to a guided review or an isolated specialist tool. The case layer in [case.py](../src/credit_review/workflow/case.py) owns the active file, visited sections, requested model checks, assumptions, comments and confirmation. The [reader](../src/credit_review/workflow/reader.py) supplies common evidence. The optional FastAPI service continues to expose the synthetic calculation only.

```mermaid
flowchart TD
    S[Select one file] --> A[Synthetic borrower and facility]
    S --> P[Public filing with verified SHA-256]
    A --> T[Select matching signed term]
    T --> Q[Optional Qwen extraction]
    Q --> V[Verify term and scope]
    T --> V
    V --> C[Current action and separate rate test]
    P --> F[Statement reader]
    P --> D[Debt and maturity reader]
    F --> J[Check year, currency, scale, page and amount]
    D --> J
    J --> B[Evidence cards and source images]
    B --> L[Optional Qwen ranking]
    P --> M[BM25 with optional MiniLM fusion and reranking]
    P --> O[Tesseract page review]
    J --> H[Separate repayment simulation]
    B --> R[Request evidence]
    L --> R
    M --> R
    O --> R
    H --> R
    R --> X[Review sections and confirm]
    C --> X
    X --> Y[Local memo and JSON]
```

Only the synthetic lane has signed terms. The public lane can show incomplete rows, unverified leads and a hypothetical payment analysis. The system never copies inputs across lanes. A change to the active file discards the draft. Changes to evidence, inference results, assumptions or the comment invalidate the prior acknowledgement. The export validates the selected file again and includes a SHA-256 of the exact memo text. This checksum supports comparison across the two downloads. It provides no authentication or immutable audit log.

The client needs a live Streamlit session. Workers are lazy, locked and cached by process. Model inputs are scoped to a selected synthetic term, fixed evidence cards or filtered text windows from the public filing. The handoff comment stays outside the model path. There is no customer intake, authentication, persistent queue or approval endpoint. See [workflow and validation](24-Integrated-Review.md).

## Reliability and disclosure ranking in v2.3

The integrated reader accepts 46 verified public reports. The legacy specialist readers retain their original registers for experiment reproducibility. [Section parsing](../src/credit_review/workflow/sections.py) follows the original debt decode. It checks the source digest, period, currency and unit, aligns comparative columns, and uses local heading context to recover eligible rows. Existing and ambiguous keys are protected. A subsequent alignment check compares shared finance and debt rows before the balances reach the UI.

[Coverage](../src/credit_review/workflow/coverage.py) records the five categories, their page references, the extraction method and unresolved items. The memo and JSON carry those limitations forward. The public lane never converts a missing line into a zero. The manifest contains identity and provenance only. Evaluation labels and predictions stay outside the case path.

The separate maturity panel shows the three highest lexical candidates. An optional local MiniLM worker scores the same candidate set. Its ranking cannot write to the debt ledger. An issuer switch clears the ranking and a ranking change resets the handoff confirmation. These maturity leads are separate from the covenant search on the Terms screen.

[Study report](25-Reliability.md) · [Streamlit panels](../apps/reliability_view.py) · [Integration tests](../tests/test_reliability.py)
