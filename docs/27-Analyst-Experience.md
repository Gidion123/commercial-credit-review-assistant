# Commercial credit review from the analyst’s desk

The analyst needs to establish which borrower owes what, whether the signed test is met today and what evidence to request next. The [Basel Committee’s credit risk guidance](https://www.bis.org/committees/bcbs/basel-consolidated-guidelines/module/cri/10) informed the focus on repayment capacity, covenant monitoring and documentation. The cases are independent portfolio exercises. They do not describe OCBC’s internal process.

## Review a case

1. **Overview.** Open ND-1 in Case review. Confirm the borrower, lender, facility and reporting scope. Read the current action first. Review desk is a separate comparison tool with its own settings.
2. **Financials.** Reconcile the borrower’s available cash with principal and interest. On public reports, inspect the original statement page and printed unit. Missing balances stay unknown.
3. **Terms.** Check the applicable clause and the reason for excluding alternatives. A receipt for financial statements is insufficient evidence of a waiver. The optional **Verify signed term** action runs Qwen locally. Auto starts with the standard reading and can retry an eligible mismatch once. **Advanced settings** exposes Standard reading (E5) and Check units and limits (E6). PDF evidence defaults to Indonesian filing (E7) for local terminology. The independent verifier can reject a proposal under any method.
4. **Scenario.** Change the loan rate and compare projected payments with the cash required by the covenant. A public filing alone cannot establish contractual compliance. Keep the reported floating balance and manually entered assumptions separate.
5. **Handoff.** Check the memo, record any issue and confirm the evidence before downloading text and JSON. Changing an assumption withdraws confirmation. When switching files, keep or discard a draft containing manual amounts, a changed rate or an analyst comment. Download before closing the session. No credit approval or transmission occurs.

## Why the rate control matters

[Bank Indonesia](https://www.bi.go.id/id/fungsi-utama/moneter/Default.aspx) describes the time lag in policy transmission. [OCBC’s base lending rate disclosure](https://www.ocbc.id/id/suku-bunga-dasar) explains how funding costs, overhead and margin enter pricing. For an actual loan, check the agreed reference rate, spread, reset date, hedges, caps and floors. A fixed coupon remains unchanged during its fixed period. The app receives no live interest rate feed.

ND-1 uses a fictional floating rate of 9.00% on IDR 10 billion with immediate repricing for 12 months. Cash stays at IDR 1,560 million, scheduled principal at 300 million and base interest at 900 million. Each basis point adds IDR 1 million of annual interest. The signed minimum is 1.25×.

| Change | Loan rate | Debt service | Projected DSCR | Cash above or below minimum |
|---:|---:|---:|---:|---:|
| 0 bp | 9.00% | 1,200 | 1.300× | +60.00 |
| +25 bp | 9.25% | 1,225 | 1.273× | +28.75 |
| +48 bp | 9.48% | 1,248 | 1.250× | 0.00 |
| +49 bp | 9.49% | 1,249 | 1.249× | −1.25 |
| +50 bp | 9.50% | 1,250 | 1.248× | −2.50 |

Amounts are IDR million. Coverage equals available cash divided by debt service. The cash margin equals available cash less 1.25 times debt service. The comparison uses unrounded amounts. At +50 bp, IDR 310 million remains after scheduled payments, while the covenant requires a cushion of IDR 312.5 million. Ask for an updated forecast and confirm the next reset. This scenario alone establishes neither a missed payment nor a current breach.

## What the walkthrough changed

| Problem observed | Change and verification |
|---|---|
| Prompt codes appeared before the analyst had seen the evidence. | Auto is selected by default. Switching methods clears prior contract readings. Verified the live retry controls and simulated a model outage. |
| The presets skipped the first whole basis point below the minimum. | A [range slider with exact entry](https://designsystem.digital.gov/components/range-slider/) and quick choices supports 0–100 bp for ND-1 and 0–500 bp for public sensitivities. Tested mouse drag, keyboard arrows, numeric entry and touch presets. |
| A negative number lacked units and could be mistaken for a payment deficit. | Show the loan rate, incremental interest, DSCR, covenant gap and remaining cash. Cross-checked all 101 ND-1 settings through the API. |
| A reviewer could lose edits on a file switch. | Added keep and discard paths and tested both. Checked that an unavailable filing leaves the previous draft recoverable. The [review-before-submit pattern](https://design-system.service.gov.uk/patterns/check-answers/) also informed the memo preview and correction path. |
| A filing could be mistaken for an agreement. | Checked public cases with statement evidence, incomplete coverage and OCR-only leads. Contract conclusions remain withheld. |

## Reproduce the checks

Start the [workstation app](../README.md#python-workstation) on port 8517. In the same Conda environment, use a second terminal.

```bash
python scripts/rate_browser.py
python scripts/portfolio_browser.py --model --filings
python scripts/workflow_browser.py
python scripts/workflow_latency.py
```

The rate check needs Chrome and the packaged synthetic cases. The integrated runs require the [local models and registered documents](../RESEARCH.md#run-locally). The last two scripts refresh their local browser reports.

- Chrome covered all 13 destinations. The integrated test exported four fictional cases and CTRA, TLKM and ULTJ. The business demo also checked SSIA’s debt evidence. The rate test verified matching downloads, a changed scenario and reconfirmation at 1360, 390 and 360 px. Narrow widths used browser emulation.
- In 30 warm switches between +48 and +50 bp, median click-to-result time was 117.83 ms and p95 was 142.33 ms. This measures browser updates only. One separate end-to-end run took 14.63 s for ND-1 local inference, 5.40 s for CTRA hybrid retrieval and 1.95 s for ULTJ page OCR. These single observations vary with hardware, model loading and concurrent work.
- These automated checks provide no direct estimate of analyst time saved or credit losses prevented. The next validation should compare unaided and assisted reviews with credit analysts, measuring time including verification, missed material breaches and incorrect facility selection.
