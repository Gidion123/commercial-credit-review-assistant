# Independent issuer evaluation and reliability · v2.3

## Release decision

The integrated workflow can now recover selected bank balances when the printed description depends on a section heading. The analyst sees the wording used, the statement page and any unresolved categories. A missing amount remains unknown. The workflow still requests a facility-specific repayment schedule and a signed agreement.

The main uncertainty is generalization. The first challenger tied the original reader. The next revision gained one amount in five new filings. A further check on five additional filings tied again. That is enough to demonstrate a controlled change in a portfolio. It does not establish a bank-wide performance improvement.

[Study plan](../data/reliability/protocol.md) · [PDF register and hashes](../data/reliability/sources.json) · [Architecture](05-Architecture.md) · [Browser test](../scripts/reliability_browser.py)

## Business use and boundaries

A lender needs to distinguish a short-term facility, the current portion of a term loan and the remaining non-current debt. Treating an entire term loan as due within a year can distort liquidity analysis. Omitting the current portion can understate refinancing needs. Even a correctly extracted carrying amount cannot establish contractual principal and interest due.

The review uses public consolidated statements. The five targets are short-term bank loans, current and non-current portions of bank term loans, and current and non-current lease liabilities. Financial performance, total debt completeness, forecast cash flows, signed covenants and OCR were outside this accuracy benchmark. It has a different target population from the earlier [debt evaluation](23-Debt-and-Repayment.md). It does not supersede that result.

## Data and reference construction

Nineteen additional issuers contributed 2,577 pages of FY2025 financial statements. The [source register](../data/reliability/sources.json) links the exact public PDFs hosted by Indo Premier. Each PDF was checked against the earlier local corpus for duplicate content. Screening used reporting scope, currency, period and availability of a liabilities page. The study covers native text in consolidated IDR reports across multiple sectors. All reports share one year and distributor. Issuers may use similar templates or have common ownership.

| Stage | Issuers | Use |
|---|---|---|
| Development | TAPG, HEAL, SIMP, CASS, ELSA | Inspect documents, create labels, experiment with section context |
| First blind | SSIA, AUTO, MTDL, DMAS | Freeze the first candidate before transcribing the four answer pages |
| Transfer | SRTG, PTPP, WTON, SRAJ, SMRA | Test the repaired candidate on five untouched issuers |
| Additional safety | CSAP, MAIN, IMAS, BISI, CMNP | Test the nested-heading change on five further issuers |

FREN returned HTTP 404 and RALS lacked consolidated scope. MNCN and TOTL were outside the first eligible quota. JKON and PNLF were reserves for the additional check. Temporary download failures on SSIA and AUTO were recovered before assignment. No issuer was removed because the reader failed.

For each blind stage, the prediction notebook wrote a separate output before reference transcription. The reference was read from the PDF image and ambiguous labels were checked against original text. The app never reads these gold files. The same author performed engineering and reference review. Independence here means separation by issuer and prediction order. There was no external assessor, second annotator or OCBC involvement. File hashes support replay checks and are not an external timestamp.

[Development labels](../data/reliability/dev.json) · [First blind labels](../data/reliability/blind.json) · [Transfer labels](../data/reliability/transfer.json) · [Safety labels](../data/reliability/safety.json)

## Experiment results

Score a positive only when the debt category, signed amount, printed unit, currency, year and PDF page all match. Recovery equals exact matches divided by eligible printed amounts. Exact precision divides exact matches by returned amounts. A wrong return includes any populated null slot. A dash, combined lender line, unclassified borrowing or amount without a separately printed subtotal does not create a positive reference.

| Stage | v2.2 | Candidate | Incorrect returns | Held positives | Interpretation |
|---|---:|---:|---:|---:|---|
| Development, A | 17/20 | 20/20 | 0 | 0 | Used to design the change |
| [First blind, A](../reports/reliability/blind_metrics.json) | 8/12 | 8/12 | 0 | 4 | No gain on new issuers |
| [Repair replay, B](../reports/reliability/blind_replay.json) | 8/12 | 12/12 | 0 | 0 | Known errors informed the repair |
| [Transfer, B](../reports/reliability/transfer_metrics.json) | 7/11 | 8/11 | 0 | 3 | One more correct row, SRAJ |
| [Transfer replay, C](../reports/reliability/nested_replay.json) | 7/11 | 9/11 | 0 | 2 | WTON was inspected before this change |
| [Additional safety, C](../reports/reliability/safety_metrics.json) | 12/15 | 12/15 | 0 | 3 | No gains or losses relative to B or v2.2 |
| [Final regression, C](../reports/reliability/release_metrics.json) | 44/58 | 53/58 | 0 | 5 | All 19 known reports, including development and repairs |

On the final regression, exact recovery rose from 75.9% to 91.4%, a gain of 15.5 percentage points. Exact precision was 53/53 for the returned values. All 37 non-eligible slots stayed empty. The baseline already had no incorrect returns here. The measured gain is in recovery. A small sample with no observed wrong returns cannot guarantee a zero error rate.

The [issuer sensitivity analysis](Experiment-Log.md#study-102) removes one transfer issuer at a time. Without SRAJ the improvement disappears. Reporting the 53/58 regression as blind accuracy would materially overstate the evidence.

## Error analysis and controls

- **A, development.** TAPG and SIMP used a current-portion heading above a long-term bank label. ELSA joined an amount and alphanumeric note references. Require a compatible comparative column before adding a value.
- **B, after first blind.** [SSIA, PDF page 12](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/SSIA_Q4_2025.pdf#page=12) prints the word Bank under two different headings. The current portion is IDR 197,752,259,907 and the non-current portion is IDR 1,532,520,096,167. The repair also handles the abbreviated AUTO heading and the wrapped MTDL label. Generic short-term borrowing remains separate from explicitly identified bank debt.
- **C, after transfer.** [WTON, PDF page 13](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/WTON_Q4_2025.pdf#page=13) places a long-term liability heading under a current-portion heading. Retain the outer context until a new section or quantified line interrupts it. The separate current bank value is IDR 68,351,000,000.
- **Unresolved.** [PTPP, PDF page 19](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/PTPP_Q4_2025.pdf#page=19) has a third comparative column. Two lease amounts remain held. [CMNP, PDF page 6](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/CMNP_Q4_2025.pdf#page=6) uses spaced year digits. Three bank amounts remain held. Review these manually. The source can still supply other financial lines.
- **Historical regression.** [All 27 prior integrated reports](../reports/reliability/historical.json) preserved all 69 earlier bank and lease rows. One additional JPFA current portion was checked against [page 14](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/JPFA_Q4_2025.pdf#page=14). The supplement never replaces an existing or ambiguously resolved key.

## AI evaluation

The extractor improvement comes from document structure and deterministic checks. MiniLM was evaluated independently for ranking liquidity maturity tables. Qwen remains available for verified synthetic terms and prioritizing financial findings. This release makes no new Qwen accuracy claim.

The [ranking experiment](Experiment-Log.md#study-95) saved both orders before [page labels](../data/reliability/maturity.json) were scored. Both rankers used the same shortlist of at most eight pages and the same two-language query. One manually located FY2025 page per eligible issuer was scored. A page outside the shortlist counts as a miss.

| Ranker | Hit@1 | Hit@3 | Mean reciprocal rank |
|---|---:|---:|---:|
| Lexical heuristic | 11/13 | 13/13 | 0.897 |
| Lexical plus MiniLM | 10/13 | 13/13 | 0.872 |

The blend promoted a 2024 table above the FY2025 table for TAPG. SSIA illustrates why the first page may only contain the introduction. Keep lexical ordering as the default, show the top three and offer the blend for comparison. PTPP page 173 describes liabilities but also lists receivables. Counting it as relevant changes first hits to 12/14 and 11/14 respectively, leaving the decision unchanged. This benchmark is for finding a page. The analyst must verify the reporting year, instrument and bucket before using a figure.

[Ranking outputs](../reports/reliability/ranks.json) · [Retrieval scorecard](../reports/reliability/retrieval_metrics.json) · [Sensitivity](Experiment-Log.md#study-102)

Median MiniLM scoring time across the 14 original queries was 52.5 ms, excluding worker start. The extra section pass took a median of 21 ms in the 19-document release replay. These component timings exclude navigation and analyst time.

## Integration and user checks

In **Case review**, choose **SSIA → Financials → Check bank and lease balances**. Locate both bank lines and their source context. Open **Inspect maturity pages** and compare the three leads with MiniLM. The table follows the liquidity discussion on page 150. Move through Terms and Scenario, confirm the source limitations and compare the downloaded memo with the JSON. Switch to CMNP to see why the same system can withhold all five categories. Use **AI evaluation** for the original scores.

[Balance review](../reports/demo/reliability-balances.png) · [Page comparison](../reports/demo/reliability-rank.png) · [Mobile check](../reports/demo/reliability-mobile.png) · [Evaluation view](../reports/demo/reliability-metrics.png)

The [Chrome run](../reports/reliability/browser.json) opened 19 new reports in sequence, completed the five stages and compared all downloaded memos with their JSON counterparts. All 53 returned slot amounts and PDF pages matched the recorded regression. Every public handoff requested evidence and left approval disabled. The maturity ranking cleared when switching files. No page errors were captured. A separate [workflow regression](../reports/reliability/workflow_regression.json) passed seven existing cases, eleven additional views, local Qwen, OCR and hybrid retrieval. A follow-up phone-width check opened WTON's balance details at 390 pixels and confirmed the content remained visible without horizontal overflow.

Median time from scripted file selection to the overview was 2.086 s, with nearest-rank p95 of 3.606 s on 19 observations. The selection script includes typing and deliberate waits. The first SSIA MiniLM comparison took 3.900 s including UI and worker overhead. Other verification was running on the same Mac. These figures describe one local run and cannot establish an operational service level or analyst time savings.

The full local suite passed 353 tests. The optional PDF and model assets are excluded from the ZIP. The archive supports recorded notebook replay and synthetic cases. A Starlette test-client deprecation warning remains. Testing used scripted analyst tasks, without customer records or internal bank systems.

## Reproduction

From the repository root, follow the [local setup](../README.md#run-locally). The first two commands below use the development environment and recorded data. The full local suite needs all prior collections, optional OCR assets and model weights. The Chrome script requires a running Streamlit instance on port 8517 and an installed Chrome browser.

~~~bash
python -m pytest -q
python scripts/notebooks.py
python scripts/fetch_filings.py --reliability
CHECK_VISION=1 python -m pytest -q
python scripts/reliability_browser.py
~~~

The consolidated notebook scores recorded predictions. The first-view results are pinned by digest in [the tests](../tests/test_reliability.py). For a new experiment, work in an isolated copy, retain the original predictions, redirect the notebook output directory to an empty location, then set LIVE23=1 for the specific experiment. The writer refuses to replace evidence. Historical reproductions with known labels remain replays.

## What still needs verification

Keep three-column and spaced-year layouts on manual review until a further issuer-disjoint trial. Obtain two independent reviewers for disputed scopes and combined facilities. Test another reporting year and publication channel. Evaluate current and non-current payment schedules separately from the carrying-value benchmark. Measure analyst corrections and missed escalations before claiming operational value.
