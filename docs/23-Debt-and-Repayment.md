# Debt and repayment capacity · v2.1

**Decision.** Release as a local, supervised portfolio demonstration. The reader can locate useful evidence, but its first-run coverage on new layouts is low. A reviewer should independently check the original filing and facility documents. The tool makes no lending decision.

[System design](05-Architecture.md) · [Scorecard](../reports/debt/scorecard.json) · [Execution checks](../reports/debt/verification.json) · [Browser timings](../reports/debt/browser.json)

## 1. The analyst's question

How much financing could reprice, what cash payments fall due in the next year, and what evidence is still needed to assess repayment capacity?

A carrying amount is an accounting balance. A maturity table can include principal and future interest. Historical cash payments are a third measure. Adding them or substituting one for another distorts the result. [IFRS 7, paragraph 39 and B11D](https://www.ifrs.org/content/dam/ifrs/publications/pdf-standards/english/2021/issued/part-a/ifrs-7-financial-instruments-disclosures.pdf?bypass=on) motivates reading undiscounted flows separately. [The IFRS discussion of financing liabilities](https://www.ifrs.org/news-and-events/news/2019/02/feature-changes-in-financing-liabilities/) explains why non-cash changes also matter.

The [World Bank discussion of debt-service coverage](https://ppp.worldbank.org/financing/issues-in-project-financed-transactions) motivates comparing available cash and scheduled service for the same period. The [IMF corporate stress study](https://www.imf.org/external/pubs/ft/wp/2015/wp15216.pdf) motivates testing sensitivity to rates. These are analytical references. The application makes no claim about OCBC underwriting policy or future central bank decisions.

## 2. Walk through a real filing

Open **Debt review → TLKM → Analyze debt**. All amounts below are in billions of rupiah. Page references use the PDF viewer.

| Evidence | FY2025 calculation | Interpretation |
|---|---|---|
| [Balance sheet, p. 9](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TLKM_Q4_2025.pdf#page=9) | Short bank loans 6,929. Other loan lines 17,746 + 26,099. Leases 5,590 + 18,547. | A bank-only label on the face statement misses the broader loan categories. |
| [Maturity note, p. 121](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TLKM_Q4_2025.pdf#page=121) | Bank carrying values 6,929 + 41,149 = 48,078. Add bonds 2,696 and leases 24,137 to reach 74,911. | This is an alternative breakdown of overlapping obligations. |
| [Interest rate note, p. 120](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TLKM_Q4_2025.pdf#page=120) | Fixed 37,407 + floating 37,504 = 74,911. | The two disclosures reconcile. Floating loans represent 50.1% of this split. |
| [2026 outflows, p. 121](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TLKM_Q4_2025.pdf#page=121) | Bank payments 6,929 + 19,003 = 25,932. The note separately lists bonds of 296 and leases of 6,844. | The headline shows bank payments only. Verify the borrower's scope before using this schedule. |
| [Income statement, p. 10](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TLKM_Q4_2025.pdf#page=10) | Operating profit 34,648 + D&A 37,649 = 72,297. | A simple EBITDA proxy. Confirm adjustments in the agreement. |

In **Trace amounts**, inspect the floating-rate borrowing and long-term bank balance. In **Rate stress**, set the slider to 25 bp. Full annual repricing gives 37,504 × 25 / 10,000 = **93.76**. The issuer describes a sensitivity of approximately 94 on page 120. The rounded amounts agree in magnitude. The demonstration omits reset timing, hedging and tax effects. A 200 bp shock produces 750.08 under the same assumptions. The 2024 comparison is restated.

![Source evidence](../reports/demo/debt-source.png)

**Other cases.** [INTP, pp. 12 and 103](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/INTP_Q4_2025.pdf#page=103) shows short-term bank debt of 1,000,000 and first-year bank payments of 1,100,000 in IDR millions. [MAPA, p. 100](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/MAPA_Q4_2025.pdf#page=100) separates three lease buckets in year one. Their sum is 88,542 + 159,487 + 657,327 = 905,356 in IDR millions. [DSNG, p. 87](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/DSNG_Q4_2025.pdf#page=87) separates interest on loans, bonds and leases from other finance costs.

![Three lease buckets](../reports/demo/debt-buckets.png)

## 3. Research and evaluation sequence

The [original plan](../data/debt/plan.json) allocated 12 companies. A [further holdout](../data/debt/final_plan.json) added three fresh issuers after the transfer test. The [first register](../data/debt/sources.json) and [additional register](../data/debt/extra.json) include URLs, page counts and SHA-256 digests for 15 new FY2025 reports spanning 1,687 pages. The registered PDF bytes are the only input to the numeric reader. Reference pages and answers remain outside the app.

1. [EDA](Experiment-Log.md#study-73) covered 477 pages of AKRA, CMRY, DSNG and INTP. Mentions of banks and rates also occur in accounting policies, employee benefits and asset notes. A single keyword is insufficient.
2. [Retrieval](Experiment-Log.md#study-74) compared weighted bilingual search against a combination of lexical score and multilingual MiniLM similarity on up to eight candidates. The model sometimes promoted the prior period or an asset table. Lexical ordering remains the default. Live MiniLM is available for comparison.
3. [Row extraction](Experiment-Log.md#study-75) improved development statement matches from 12/23 to 22/23 with section context. Both approaches found 9/9 maturity amounts. [Sensitivity experiments](Experiment-Log.md#study-76) separated scheduled interest from interest expense.
4. [First test](Experiment-Log.md#study-77) preceded [layout diagnosis](Experiment-Log.md#study-78). Bullet rows lost their parent section. An abbreviated thousands unit, wrapped labels and different maturity headers caused holds.
5. [Transfer test](Experiment-Log.md#study-79) exposed missing support for negative calendar outflows and partial-year buckets. [The next experiment](Experiment-Log.md#study-80) raised the candidate budget from three to five and checked bucket sums against row totals.
6. [Final locked test](Experiment-Log.md#study-81) included a mixed scan and native text report. [OCR triage](Experiment-Log.md#study-82) then compared Tesseract at 190 and 260 dpi on manually selected ULTJ pages. Use **ULTJ → PDF page 5 → Read with Tesseract**. The higher resolution preserved a comparative thousands separator. The app excludes these unverified rows from calculations.
7. [Release replay](Experiment-Log.md#study-83) and [total-column regression](Experiment-Log.md#study-84) repaired an overly broad total detector. The [post-browser reconciliation](Experiment-Log.md#study-85) confirmed the TLKM split and rejected a one-unit mismatch. This additional check has only one positive layout.

## 4. Results and limitations

Each reference requires an exact signed 2025 value in the printed unit, currency, year and PDF page. The primary set includes explicitly identified short-term, current and non-current bank debt, current and non-current leases, finance cost or interest expense and pretax profit. The secondary set includes first-year contractual bank and lease payments. A split first year must sum the relevant buckets. Dashes, mixed bank and non-bank balances and unnamed instruments are outside the target set.

| Frozen first attempt | Statements | First-year amounts | Exact overall | Held | Lexical / hybrid top-1 page |
|---|---:|---:|---:|---:|---:|
| GOOD, CPIN, PWON, SMSM, WOOD | 14/27 | 0/9 | 14/36 | 22 | 5/5 and 4/5 |
| TLKM, CLEO, MAPA | 9/16 | 1/7 | 10/23 | 13 | 2/3 and 2/3 |
| ULTJ, LSIP, GGRM | 6/11 | 0/3 | 6/14 | 8 | 2/2 and 2/2 |

Each test used a different frozen reader. LSIP had no qualifying contractual table in the reference, so the last retrieval denominator is two. All returned scored fields matched on these runs. Most first-year fields were withheld. The latest blind score of **6/14** is the most recent measure of performance on fresh reports. No general accuracy claim is justified.

The post-repair [packaged trace](../reports/debt/packaged.json) matches **97/105** known amounts including development, or **66/73** on previously tested issuers. DSNG pretax profit has a broken sign in native text. ULTJ lacks a usable text layer for its primary statements, so all seven amounts remain held. Rate hints, extracted note interest components, operating profit, D&A and the one-layout reconciliation have exploratory checks only. Labels came from a single annotation pass with rendered pages. No independent credit analyst adjudicated them.

## 5. Coverage and stress controls

DSCR = CFADS / (scheduled principal + cash interest due). Annual cash interest is distinct from accrued interest expense. Estimated EBIT = pretax profit + entered interest expense. Estimated EBITDA adds entered depreciation and amortization. Interest coverage divides estimated EBIT by the entered interest expense. Historical finance cost coverage on the overview uses the reported finance-cost line and is a separate proxy.

Test an illustrative annual scenario in printed units. Enter debt 75,000, unhedged floating exposure 30,000, principal 10,000, cash interest 5,000, CFADS 18,000, interest expense 4,500 and D&A 37,000. At +100 bp, incremental interest is 300. DSCR declines from 1.200× to 1.176×. These inputs are synthetic. Neither reported CFO nor current carrying debt is automatically treated as CFADS or principal. A missing denominator, nonpositive debt service or invalid exposure prevents the affected calculation.

![Illustrative shock](../reports/demo/debt-shock.png)

For a real review obtain the executed facility definitions, legal-entity accounts, hedges and reset dates, a principal schedule and a cash bridge. Confirm the reporting window and currency. The next validation should include an independent second reviewer and previously unseen signed schedules.

## 6. Reproduce

Use the environment in the [README](../README.md). The native reader needs no API key. Restore all 15 filings before running the live tests. MiniLM and OCR are optional in the interface and required for the complete Chrome test.

```bash
python scripts/fetch_filings.py --debt
python scripts/setup_models.py
CHECK_VISION=1 python -m pytest -q tests/test_debt.py
python -m streamlit run apps/streamlit_app.py --server.address 127.0.0.1 --server.port 8517
# In a second terminal with Chrome installed
python scripts/debt_browser.py
```

[The final Chrome run](../reports/debt/browser.json) observed a median 1.36 seconds from click to result and 1.11 seconds for the local pipeline. These include concurrent testing and exclude optional inference. One MiniLM comparison took 144 ms of inference. OCR on ULTJ pages 5 and 7 took 1.59 and 2.12 seconds at 260 dpi in the notebook. These are workstation observations.

Notebooks replay saved results by default. Experimental live cells use exclusive writes to preserve the first runs. Use the CLI tests to re-extract the registered PDFs. The ZIP excludes source PDFs, environments and model weights. The debt workflow is in Streamlit. The API retains its earlier synthetic rules scope.
