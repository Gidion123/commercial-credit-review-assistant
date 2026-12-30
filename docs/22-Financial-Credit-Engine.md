# Financial Credit Analysis Engine · v2.0

**Release decision — analyst demonstration.** The engine compares two annual periods, flags evidence that needs reconciliation, and lets the analyst test a rate increase. It supports twelve registered FY2025 consolidated financial statements. No bank data, internal OCBC criteria, credit ratings or assumed covenant thresholds enter the review.

[Architecture](05-Architecture.md) · [Source register](../data/finance/sources.json) · [Scorecard](../reports/finance/scorecard.json) · [Verification](../reports/finance/verification.json)

## 1. What should a credit analyst investigate first?

Open **Credit analysis → CTRA → Read statements**. The [income statement on PDF page 12](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/CTRA_Q4_2025.pdf#page=12) and [cash flows on page 14](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/CTRA_Q4_2025.pdf#page=14) tell different stories.

| CTRA, IDR millions except ratios | FY2025 | FY2024 | Change |
|---|---:|---:|---:|
| Revenue | 12,616,695 | 11,187,565 | +12.8% |
| Net profit | 2,817,589 | 2,327,968 | +21.0% |
| Operating cash flow | 79,382 | 2,985,452 | −97.3% |
| Operating cash flow / net profit | 0.028× | 1.282× | −1.254× |

A reviewer who looked only at earnings could miss weaker cash generation. Start with a bridge from earnings to cash. Ask for project collections, changes in inventory and the timing of supplier payments. Compare those movements with the upcoming repayment schedule. The annual figures alone cannot identify the cause or establish a missed payment. Confirm whether the actual borrower is the consolidated group or a particular legal entity before using any figures for a facility.

In **Source rows**, select **Operating cash flow** and verify both columns and the highlighted row. In **Overview**, open **Reconciliation details**. Try ASRI to see a missing input and ACES for a decline in profit alongside a rise in operating cash.

![Operating cash evidence](../reports/demo/finance-source.png)

## 2. Research and scope

- [IAS 7](https://www.ifrs.org/issued-standards/list-of-standards/ias-7-statement-of-cash-flows.html/) provides the rationale for checking the relationship between cash flows and the statement of financial position. A difference may reflect a definition or reconciliation item. The prototype asks for review instead of forcing equality.
- The [World Bank project finance guide](https://ppp.worldbank.org/financing/issues-in-project-financed-transactions) describes debt service coverage using cash available and debt service for the relevant period. A signed agreement may define the numerator, permitted adjustments and period differently. The engine never substitutes operating cash flow for CFADS.
- The [IMF study on corporate stress testing](https://www.elibrary.imf.org/view/journals/001/2015/216/article-A001-en.xml) motivates testing interest coverage under shocks. Here the analyst controls a single annual shift. The application makes no prediction about Bank Indonesia.
- The [SEC discussion of non-GAAP measures, section 103](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/non-gaap-financial-measures) illustrates why earnings measures need explicit definitions. This is a disclosure design reference only. The app labels its simplified EBIT and EBITDA calculations as estimates.
- The local [Qwen3-VL-2B-Instruct model](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) receives text evidence and ranks it. Native PDF geometry preserves precise page coordinates. These reports did not require OCR for the selected rows. The [scan experiment](20-Scan-Robustness.md) remains separate.

## 3. Data and experiments in order

The [plan](../data/finance/plan.json) assigned 12 distinct reports, 1,650 pages in total, to three issuer groups. The register records download links, page counts and SHA-256 digests. The files come from the public Indo Premier archive. Amounts stay in each filing's printed units.

| Group | Issuers | Purpose |
|---|---|---|
| Development | INDF, ASII, SCMA, AMRT | Food, diversified businesses, media and retail. Explore layout, select prompts and design checks. |
| First blind run | SIDO, LPPF, ASRI, PTBA, JPFA | Wellness, department stores, real estate, mining and poultry. Evaluate a locked reader. |
| Transfer | CTRA, ROTI, ACES | Property, bakery and home improvement. Evaluate the revision before inspecting its errors. |

1. [64 · EDA](Experiment-Log.md#study-64) examined 638 development pages. The preliminary scan counted 81 pages with candidate headings. Notes and index references can mention the same statement. Numeric density, visible titles and contiguous page groups reduced this ambiguity.
2. [65 · Signed rows](Experiment-Log.md#study-65) and [66 · Validation](Experiment-Log.md#study-66) compared single-line labels with bounded line joining. A substring search mistook *lanjutan* for the unit *juta*. Word boundaries, separate tax labels and exclusion of note references resolved the development cases. Development reached 20/20 main pairs and 4/4 cash comparisons.
3. [67 · Model experiment](Experiment-Log.md#study-67) compared two prompts, checked decimal formulas and exercised missing inputs before testing new issuers.
4. [68 · First blind run](Experiment-Log.md#study-68) verified the [reader freeze](../data/finance/blind_freeze.json) and [reference lock](../data/finance/blind_lock.json). [69 · Diagnosis](Experiment-Log.md#study-69) revisited those reports after scoring.
5. [70 · Transfer](Experiment-Log.md#study-70) applied a [new freeze](../data/finance/transfer_freeze.json) and [separate labels](../data/finance/transfer_lock.json). [71 · Controls](Experiment-Log.md#study-71) tested missing data, invalid outputs and sensitivity. [72 · Replay](Experiment-Log.md#study-72) checked the final repair on known examples.
6. The [runtime modules](../src/credit_review/credit_analysis) and [Streamlit view](../apps/finance_view.py) followed the notebook experiments. Tests compare actual PDF output with the release snapshots.

## 4. What the evaluation measures

One pair comprises both values for a single line item, including sign, column order, years, currency, scale and PDF page. The five main items are revenue, pretax profit, net profit, operating cash flow and closing cash. Cash from the balance sheet is a separate comparator. A held field counts against exact match. References were transcribed from rendered statements in one annotation pass and locked before scoring. The extraction path has no access to those answers. No second reviewer independently adjudicated the labels.

| Run | Single-line baseline | Reader exact | Held | Incorrect returned | Balance cash exact |
|---|---:|---:|---:|---:|---:|
| First blind, five issuers | 12/25 | 21/25 (84%) | 4 | 0 | 3/5 |
| First repair, same issuers | — | 25/25 | 0 | 0 | 5/5 |
| Fresh transfer, three issuers | 8/15 | 12/15 (80%) | 3 | 0 | 3/3 |
| Final replay, eight known issuers | — | 40/40 | 0 | 0 | 8/8 |

The two blind runs used different revisions. Neither provides an unbiased estimate for the final reader. Zero incorrect returned values in these small samples cannot establish a zero error rate. The six reference items contained no negative amounts. Unit tests cover signed and malformed strings, but real loss-making issuers remain a test gap.

**Why the reader held values.** SIDO exposed a year row treated as a profit candidate. PTBA repeated profit across pages and split a bilingual heading. LPPF used cash-on-hand and bank labels. ASRI combined sales and services. The revision excluded date rows, recognized additional labels and accepted repeated profit only when the label and both values agreed.

**What still failed on new issuers.** CTRA's combined revenue and repeated profit labels led to two holds. ACES had both ordinary and net sales. The final decoder accepts the competing total only if ordinary sales plus the separate consignment component equals net sales in both periods. These fixes require testing on fresh issuers.

**Coverage beyond the scorecard.** Eleven reports pass the selected tie-outs. ASRI lacks a verified signed tax row and remains in manual review. Four reports lack a usable finance-cost row and JPFA lacks the equity input. The historical indicators show Held when necessary. Secondary items, ratios and credit conclusions have no independent expert gold standard.

## 5. Qwen evaluation

[Prompt A](../lab/credit_worker.py) asks for a generic priority order. Prompt B explicitly prioritizes declines in operating cash and then net profit. Greedy local CPU generation returns identifiers only. Validation requires every available ID exactly once. The renderer inserts all available evidence sentences, original page citations, missing inputs and analyst caveats.

| Sample | Valid order | Correct first priority when a decline was visible | Median inference |
|---|---:|---:|---:|
| [Development A](../reports/finance/dev_qwen.json) | 4/4 | 0/3 | 3,288.5 ms |
| Development B | 4/4 | 3/3 | 3,769.5 ms |
| [Blind B](../reports/finance/blind_qwen.json) | 5/5 | 1/1 | 3,137 ms |
| [Transfer B](../reports/finance/transfer_qwen.json) | 3/3 | 2/3 | 3,639 ms |

The priority denominator excludes reports without a detected decline in the extracted cards. Missing profit can hide a decline from this metric. On ACES the transfer run led with improving cash while profit fell. A release check now moves the required decline first and flags any override. The live run may see more evidence after the reader repair. Prompt compliance measures ordering only. A simple deterministic sort can enforce the same first-item rule. An analyst comparison is still needed to justify the model's added latency for the remaining order.

![A cited analyst memo](../reports/demo/finance-memo-ACES.png)

## 6. Metrics and a reproducible scenario

Historical calculations use net profit / revenue, operating cash / profit, and total liabilities / total equity. Finance cost coverage uses (pretax profit + absolute finance costs) / absolute finance costs. Fees can enter that expense. The ratio is a proxy. The engine checks opening cash against prior closing cash, closing cash against balance cash and pretax profit plus signed tax against net profit. Missing values remain unknown. A zero or negative denominator holds the associated ratio.

For **CTRA → Rate scenario**, enter these **hypothetical** inputs in IDR millions. They exercise the calculator and convey no claim about CTRA's debt terms.

| Debt | Unhedged floating | Annual interest | Scheduled principal | CFADS | D&A | Shock |
|---:|---:|---:|---:|---:|---:|---:|
| 10,000,000 | 8,000,000 | 1,000,000 | 2,000,000 | 3,600,000 | 250,000 | +100 bp |

- Additional interest equals 8,000,000 × 100 / 10,000 = **80,000**. Only the unhedged floating balance reprices for one full year.
- DSCR falls from 3,600,000 / 3,000,000 = **1.200×** to 3,600,000 / 3,080,000 = **1.169×**. Annual interest serves as both scheduled cash interest and interest expense. Principal and CFADS stay fixed.
- The simplified EBIT estimate adds entered interest to reported pretax profit. EBITDA adds entered depreciation and amortization. Holding EBIT constant gives interest coverage of **3.867×** before and **3.581×** after the shock. Debt / equity uses entered interest-bearing debt and reported equity.
- No FX, tax shield, amortization timing, repricing floor, refinancing, or hedging changes are modeled. The memo excludes these assumptions. The JSON export identifies the scenario separately.

![Hypothetical repricing example](../reports/demo/finance-rate.png)

## 7. Reproduction and release checks

Follow the [local setup](../README.md) from the project root. Run the following with the app on port 8517, the optional local model ready and Chrome installed.

```bash
python scripts/fetch_filings.py --finance
CHECK_VISION=1 python -m pytest -q tests/test_financial_analysis.py
python scripts/finance_browser.py
```

The [browser test](../scripts/finance_browser.py) compares downloaded evidence to the independent reference file for each issuer, exercises a source image, missing data, an impossible floating balance, a valid shock, navigation, two live memo downloads, mobile width and the previous review desk. In [one local run](../reports/finance/browser.json) median click-to-result time was **1.12 seconds**, including browser polling. Median extraction was **0.79 seconds**. The two local model calls took **11.85 seconds cold** and **6.99 seconds warm** with other tests running. These are observations on a single workstation.

The distribution includes recorded outputs and excludes raw filings and weights. See [studies 64–72](Experiment-Log.md#study-64) for the original comparisons. For routine live verification, use the commands above. The broader test suite requires the older releases' local assets to run all optional checks. The FastAPI preview remains limited to synthetic rules.

**Next validation.** Freeze this release before selecting more companies. Include negative operating cash, losses, restatements, different currencies and cash reconciliations affected by overdrafts. Have a second reviewer label signed tax, costs, debt maturities and CFADS from the relevant agreements. Measure review time including verification, overlooked findings and analyst preference against a deterministic memo before making an efficiency claim.
