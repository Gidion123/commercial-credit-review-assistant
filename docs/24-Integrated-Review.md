# Integrated credit review · v2.2 workflow and validation

## Research before implementation

[OCBC Indonesia's 2025 prospectus, p. 130](https://www.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan%20Investor/Informasi%20Obligasi/ocbc-prospektus_2025#page=130) describes periodic covenant monitoring through repayment and stress testing. The [2025 annual report, p. 190](https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Laporan-Tahunan/2025/2025_annual-report-ocbc.pdf?rev=b23bd7e2ee014be0b1cd4f9f16509ba0#page=190) describes separation between business and risk functions. These disclosures establish the business context. This portfolio simulates an analyst preparing work for another reviewer. It has no access to internal screens, authorizations or customer records.

The [Basel Committee principles](https://www.bis.org/committees/bcbs/basel-consolidated-guidelines/module/cri/10) support checking repayment sources, scenarios and loan documentation. [EBA guidelines, sections 8.3–8.5](https://www.eba.europa.eu/sites/default/files/document_library/Publications/Guidelines/2020/Guidelines%20on%20loan%20origination%20and%20monitoring/884283/EBA%20GL%202020%2006%20Final%20Report%20on%20GL%20on%20loan%20origination%20and%20monitoring.pdf?idp=LegalIntelligence#page=64) informed the treatment of compliance certificates, monitoring and follow-up. The latter is a design reference for the exercise.

## Acceptance criteria

1. Select one public consolidated filing or a synthetic borrower and facility. Keep the identity and reporting basis visible.
2. Inspect financial performance, debt, maturity and cited evidence from the same verified document. Do not join unrelated reports. Preserve source limitations and the manual scan path.
3. Inspect an applicable signed term or request the executed agreement. A ranked passage and a group ratio cannot establish a subsidiary's compliance.
4. Separate today's finding from hypothetical repricing. Withhold missing or contradictory inputs. An assumption change invalidates prior confirmation.
5. Consolidate the finding, reasons, evidence gaps, scenario, provenance and reviewer comments. Require explicit analyst acknowledgement for a local handoff. Never send or authorize a decision.
6. Test switches, held outputs, model fallback, repeated navigation, export integrity, small screens and specialist tool access in Chrome. Measure application latency separately from review time.

## Analyst walkthrough

| Step | Question | Evidence and response |
|---|---|---|
| Overview | Which case am I reviewing? | Select one borrower and lender or a single issuer report. Check the scope, period, units, current action and missing items. |
| Financials | Can the borrower service the facility? | Inspect the matched payment inputs or compare consolidated profit, cash generation, debt balances and first-year payment disclosures. Open the source image. Reported operating cash flow alone cannot establish available cash under a contract. |
| Terms | What is required of this entity? | Check signed scope and date in the synthetic packet. In a public filing, inspect candidate pages and request the agreement and amendments. |
| Scenario | What could change at the next reset? | Separate the observed position from a one-year financing shock. Keep reported balances separate from assumptions supplied by the analyst. |
| Handoff | What should a second reviewer verify? | Read the finding, evidence gaps and follow-up. Add a comment, confirm review and download the matching plain-text memo and JSON. |

For this demonstration, unresolved documentation goes back to the relationship team. A verified shortfall goes to the credit reviewer for investigation, including the status of any waiver. Continuing a review leaves the remaining credit checks open. These are proposed responsibilities for a portfolio exercise.

### Two decisions worth demonstrating

**ND-1.** Available cash of IDR 1,560 million covers 300 million of principal and 900 million of interest 1.300 times. The signed minimum is 1.250. A 48 bp shock on an average floating balance of 10,000 million adds 48 million to annual interest. Coverage reaches exactly 1.250. At 50 bp, service reaches 1,250 million and coverage falls to 1.248. Cash is 2.50 million below the hypothetical requirement. An analyst should check the reset date and forecast. The current covenant remains satisfied.

**CTRA.** In the [FY2025 financial statements, PDF pages 12 and 14](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/CTRA_Q4_2025.pdf#page=12), profit rose 21.0% and operating cash flow fell 97.3%. The divergence makes collections and working capital worth investigating. It cannot determine a particular borrower's compliance. Request the legal borrower’s accounts and facility schedule before calculating contractual coverage.

## Feasibility and evaluation design

The earlier financial and debt registers cover different issuers. [Study 86](Experiment-Log.md#study-86) ran both readers on the same bytes for each of 27 known annual filings before integration. The [recorded pilot](../reports/workflow/pilot.json) contains the row counts, overlap, discrepancies and elapsed time by issuer.

| Observation | Result | Interpretation |
|---|---:|---|
| Both readers returned at least one row | 23/27 | Partial financial and debt views can coexist. |
| Only debt evidence available | 3/27 | TLKM, PWON and MAPA retain debt review. The financial comparison is held. |
| Neither returned structured rows | 1/27 | ULTJ needs manual verification. Some notes still have searchable text. |
| Shared lines agreeing on page and signed current amount | 37/37 | Internal consistency only. Both readers could agree on an incorrect value. |

This release tests integration on known documents. It adds no new blind accuracy claim. The earlier [financial](22-Financial-Credit-Engine.md) and [debt](23-Debt-and-Repayment.md) benchmarks retain their original scope. In particular, the final debt blind run recovered 6/14 targets and withheld 8. The workflow does not resolve that generalization gap.

## Controls and remaining risks

- Qwen proposes a condition for verification or orders a fixed set of public findings. A failed synthetic extraction retains the rule result with a warning. A model cannot waive an obligation.
- The obligation search filters text windows, then scores them with BM25. Optional MiniLM retrieval and cross-encoder reranking combine page rankings. Inspect the borrower, lender, facility number, effective date and continuation pages against the original. The new search has no independent relevance labels.
- Only a registered file with a matching digest can supply numbers. Conflicting scales, years or shared amounts block integration. A scan stays outside arithmetic. A blank input stays unknown.
- The visit check prevents accidental early export. It cannot prove that a human inspected every source. The acknowledgement is a session control. No production identities, approvals, retention or delivery are implemented.
- Before any pilot, obtain authorized cases and independent labels, test the same tasks with and without assistance in randomized order, and measure review time including corrections, unsupported continuations, escalation recall, wrong-facility selections and reviewer disagreement. A critical missed escalation warrants stopping that path for investigation.

## Release verification

[Chrome workflow test](../scripts/workflow_browser.py) · [Run record](../reports/workflow/browser.json) · [Regression tests](../tests/test_workflow.py) · [Architecture](05-Architecture.md)

Seven simulated analyst sessions in one browser context completed the five stages and downloaded both artifacts. The test compared the text file to the memo embedded in each JSON. It opened all eleven other sidebar views, returned to the selected step and checked navigation at 390 pixels. No browser page errors were recorded. These were scripted tasks, with no OCBC staff or private data involved.

| Test | Observed result |
|---|---|
| ND-1 | Local Qwen condition verified. An early handoff was held. Changing 48 to 50 bp after confirmation removed the downloads until review was confirmed again. |
| MP-1 and MP-2 | The same 1.200× coverage escalated against 1.250× and allowed continued review against 1.100×. The previous comment did not carry over. |
| SC-1 | Standalone coverage withheld. The group schedule and an unsigned draft cannot establish coverage. |
| CTRA | Source images, evidence ordering and hybrid retrieval worked together. Search hits remained unverified and the handoff requested evidence. |
| TLKM | IDR 37,504 billion of reported floating loans implied IDR 375.04 billion of extra interest at +100 bp under full repricing. A separate input of 500 floating against 100 total blocked export. After correction to 1,000 total, assumed coverage fell from 300/250 to 300/255 or 1.176×. |
| ULTJ | Tesseract returned review candidates on page 5. Search still identified note pages 55, 83 and 56. Unverified units blocked the simulation. |

### Failures observed during development

Some debt records lacked sector metadata. The selector now falls back to a generic description. A rapid switch during a search left Terms incomplete. The search now finishes before the findings appear, and the browser test waits for the next-step control. The scan test originally assumed that a held statement meant no searchable disclosures. The final test checks the two independent outcomes. The sidebar headings were also separated from the navigation buttons after inspecting desktop screenshots.

### Responsiveness

The [30-switch test](../scripts/workflow_latency.py) alternated 48 and 50 bp in a warm ND-1 session. [Recorded click-to-visible results](../reports/workflow/latency.json) gave a median by nearest rank of **100.43 ms** and p95 of **118.70 ms**. This measures a UI calculation.

The first local Qwen term check took 6.884 s and the first financial ranking took 7.450 s. CTRA hybrid retrieval took 5.376 s. ULTJ OCR took 1.401 s. These are single observations with local worker startup and UI overhead where applicable. Reader navigation timings also include scripted selection delays. The measurements cannot establish a productivity gain, service-level guarantee or default reduction.

### Reproduction

Run the [local setup](../README.md#run-locally) and restore the finance and debt registers. For the complete browser test, install the optional Qwen, retrieval and OCR dependencies and restore specialist PDFs. Start Streamlit on port 8517 and run the following from the project root.

~~~bash
CHECK_VISION=1 python -m pytest -q
python scripts/notebooks.py
python scripts/workflow_browser.py
python scripts/workflow_latency.py
~~~

The full local suite passed 326 tests, including one integrated exercise for each of the 27 PDFs. All 87 notebooks executed on replay. A separate run of the existing Debt review browser test passed all 15 issuers. The synthetic desk regression covered rate boundaries, lender switching, outage recovery and download. One Starlette test-client deprecation warning remains.

In a clean extraction using the development interpreter, 232 tests passed and 94 optional tests were skipped. Streamlit's test harness opened ND-1, displayed the missing-model fallback, produced both download controls, cleared them on a missing public PDF and recovered on SC-1. The archive excludes PDF binaries, model weights and virtual environments.

[Public case](../reports/demo/workflow-public.png) · [Source evidence](../reports/demo/workflow-evidence.png) · [Search results](../reports/demo/workflow-terms.png) · [Scenario](../reports/demo/workflow-stress.png) · [Mobile layout](../reports/demo/workflow-mobile.png)
