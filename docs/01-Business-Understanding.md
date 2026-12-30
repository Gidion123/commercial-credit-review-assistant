# Commercial Credit Review Assistant

**Phase 1 · Business Understanding**

Independent portfolio research on PT Bank OCBC NISP Tbk (OCBC Indonesia) · Financial statements through 30 September 2026 · Policy rates through 16 December 2026

## 01. Business decision

### 1A. What the analyst needs to decide

When a trading company submits updated financial statements, the commercial credit analyst has three options — **continue the review, request specific evidence or escalate a potential covenant exception**.

I limited the first review to one existing working capital facility on one test date. A borrower can have several facilities. Even a correct calculation can lead to the wrong decision if the analyst uses another lender’s threshold, a superseded clause or group accounts when the contract requires standalone figures.

The assistant traces each finding to the contract and financial records. The analyst decides what to do next.

### 1B. Why I chose commercial credit review

OCBC’s [2025 prospectus, p. 130][prospectus] confirms that the bank monitors covenants until repayment. Its [2025 annual report, p. 187][annual] also describes portfolio stress testing. I chose covenant monitoring because I can verify individual findings against the signed terms and financial records.

#### Why start with trading companies

At 30 September 2026, working capital loans represented IDR 77.74 trillion (40.75%) of OCBC’s [IDR 190.76 trillion in gross loans][purpose]. Including investment loans raises the share to 85.25% (IDR 162.63 trillion). These totals span all sectors. The number of trading facilities subject to review remains unknown.

| Consolidated loan balances, IDR million | 30 Jun 2026 | 30 Sep 2026 | Change |
|---|---:|---:|---:|
| Gross trading loans | 35,321,831 | 36,090,815 | +2.18% |
| Impaired trading loans | 1,195,422 | 1,410,517 | +17.99% |
| Impaired loans across all sectors | 3,396,952 | 3,872,876 | +14.01% |

Source data from OCBC’s unaudited consolidated statements, Notes 12b–c, [June 2026, PDF p. 114][june] and [September 2026, PDF p. 136][september].

**Trading accounted for 45.2% of the net increase in impaired loan balances** (IDR 215,095 million out of IDR 475,924 million). Within trading, the impaired share rose from 3.38% to 3.91%, still below [March’s 4.14%][march]. [Acquisitions changed the group’s reporting scope][scope] during the quarter. These balances alone cannot establish a sustained trend or a count of new defaults.

#### Why commercial credit over consumer credit

[Pretax profit][segments] fell 47.7% in Consumer Banking and 10.7% in Business Banking in January–September 2026 compared with the restated 2025 period. Consumer Banking faced the sharper percentage decline. Across all loans, [impairment expense][expense] shifted from a reversal of IDR 192.8 billion to a charge of IDR 735.0 billion. The bank-wide figure cannot establish how much trading contributed or whether analysts missed covenant exceptions.

I chose commercial review for two reasons. Trading contributed materially to the rise in impaired balances, and I can assess whether the assistant identifies the right clause and follow-up for each facility.

**Review timing matters.** At 30 September, [41.83% of gross loans][maturity] had less than a year to maturity. The covenant test may fall earlier, so the analyst needs the date specified in the agreement.

### 1C. How the assistant should support the decision

These proposed rules require validation with credit analysts. The first applicable action takes priority. Every open finding stays in the review note.

| Priority | When it applies | Analyst follow-up |
|---|---|---|
| **1. Escalate** | Evidence shows a shortfall, material terms conflict or a claimed waiver remains unverified. | Flag the issue for human review. Obtain the effective signed terms or waiver and record any other missing evidence. |
| **2. Request evidence** | No escalation trigger applies, but a required document is missing, outdated or covers the wrong entity or period. | Request the specific record needed. Leave the affected calculation and margin open. |
| **3. Continue the review** | Current evidence supports every applicable test and all conditions are met. | Record the results for analyst confirmation and continue the remaining credit checks. |

Each finding should identify the borrower, lender, facility, test date, effective clause and source pages. For financial tests, include the inputs, calculation, threshold and margin above or below the limit.

A borrower may have enough cash for scheduled payments and still fall short of the minimum debt service coverage ratio (DSCR). A covenant shortfall alone does not prove a missed payment. The assistant cannot approve credit, change ratings, assign watchlist status or declare default.

### 1D. How much room does the borrower have before the next rate reset?

I propose a separate sensitivity check to identify facilities where a higher loan rate could push DSCR below the contractual minimum. The current review still depends on evidence for the actual test date.

#### Why the timing matters for OCBC

At 30 September 2026, **IDR 151.77 trillion, or 79.56% of gross loans**, fell within three months of either contractual repricing or maturity, whichever came first. The first two buckets in [Note 3b(iii), PDF p. 99][repricing] give (80,296,343 + 71,475,118) / 190,761,950 in IDR million. A long-term loan can reset within weeks, which explains why this share exceeds the 41.83% due within a year on a maturity basis alone. The table does not isolate floating-rate trading loans or establish which borrowers paid higher rates.

The [BI-Rate][bi] rose from 5.75% on 23 September to 6.25% on 16 December 2026. The increase came after the September reporting period. I use **+50 basis points** as a sensitivity test on the loan rate. The actual change depends on the facility terms.

Higher rates can affect the bank and the borrower differently. In [OCBC’s September simulation, PDF p. 101][nii], parallel increases of 400 bp in rupiah rates and 200 bp in US dollar rates raised estimated 12-month net interest income by IDR 1.62 trillion on a constant balance sheet. That combined scenario cannot be scaled to infer a 50 bp impact. A borrower facing higher interest payments may still have less cash available after debt service.

#### How the result changes the review

| Contract evidence | Treatment |
|---|---|
| Rate fixed throughout the test period | Keep the contractual rate unchanged. |
| Floating rate with confirmed terms | Check the benchmark, spread, caps, floors and reset date. Apply the change only to the affected balance and period. |
| Missing reset terms or repayment schedule | Request the missing records and withhold the affected projection. |

For a minimum DSCR defined as available cash divided by scheduled principal and interest, **maximum interest = available cash / minimum DSCR − scheduled principal**. The difference between that limit and projected interest measures the remaining cushion. I would hold cash flow and principal constant to isolate the rate effect and compare the unrounded result with the exact contractual condition.

If only the projection falls short, retain the current finding and flag the next reset for analyst follow-up. Confirm the effective rate and updated cash flow before the next test. A projection alone cannot establish a current covenant breach or a missed payment.

## 02. Business success metrics

I would keep AI in the review process if it helps analysts choose the right follow-up more often or finish verified reviews faster without compromising quality. The thresholds below are proposed criteria for this portfolio project. OCBC’s public disclosures do not establish current review times, error rates or operating costs.

### 2A. Compare two credible workflows

The baseline uses a verified covenant register, a checklist and a calculator. The assisted workflow adds suggested clauses and source references. Both end when the analyst confirms the review note.

For accuracy, compare both methods on the same 30 reserved synthetic cases against a predefined answer key. Score the first attempt, including timeouts. For timing, use fresh pairs of complete cases matched by complexity. Assign one case per pair to each method and reverse the order for half the reviewers to limit learning effects. Report the number of pairs and inspect unusually slow reviews.

### 2B. Measure analyst workload and protect decision quality

**Primary KPI — median active minutes per verified review.** Start when the analyst opens the file. Include time spent locating terms, reconciling amendments, calculating, verifying, correcting and escalating. Track external waiting time and incomplete reviews separately.

| Measure | What I would report |
|---|---|
| Material misses | Current exceptions wrongly cleared out of cases requiring escalation, and missed holds out of cases requiring a hold. |
| Evidence quality | Unsupported material claims, required facts omitted and the share of required figures shown with valid sources and calculations. |
| Avoidable work | Unnecessary document requests and unnecessary escalations, each per 100 submitted cases. |
| Reliability and cost | Failures, timeouts, fallback use, elapsed time and cost per attempted review, including failed attempts. Track annual fixed costs separately. |

**Stop rule.** Withhold the affected feature after any critical error or unsupported material claim. Investigate and retest before reuse. A successful fallback must remain distinguishable from a correct first attempt.

### 2C. Estimate the value of analyst capacity

For planning, I would use the mean paired time saving, including time lost on slower cases. The median describes a typical review. The mean lets the owner estimate total hours across the workload.

- **Annual hours released** = eligible annual reviews × adoption rate × mean net minutes saved per use ÷ 60.
- **Annual capacity value** = hours released × value of an analyst hour.
- **Break-even minutes per use** = 60 × incremental annual operating cost ÷ (annual assisted reviews × value of an analyst hour).

Released hours can absorb additional reviews. Cash savings require evidence that an expense can be avoided. An investment decision must also account for implementation, security, oversight and support costs.

### 2D. Decide whether the assistant adds value

1. **Check quality first.** Require at least 27 correct primary actions out of 30, at least 90% complete matches on required clauses, zero critical errors and support for every material claim and displayed figure. All critical holds, rate scenarios and boundary tests must pass.
2. **Measure incremental benefit.** Require at least three net additional correct actions over the baseline, counting gains minus regressions, or a separate timed study showing at least a 20% reduction in median active time at equal or better quality. Calculate the reduction as the difference between the two medians divided by the baseline median.
3. **Test the economics separately.** Verify actual review volumes, adoption, time spent matching terms and costs before funding a pilot. If waiting for records dominates, test an earlier completeness check. If the benefit remains uncertain, retain the simpler workflow.

The synthetic benchmark can support a comparison of decision logic. Measuring analyst productivity requires a credible timing study. Claims about lower credit losses or a return on investment would require operational evidence.

## 03. Evidence standard

A working demo can show how a reviewer checks a term. The stronger test is whether the reviewer gets the right answer on an unfamiliar case and can identify the source of a mistake.

| Question | Available evidence | Remaining gap |
|---|---|---|
| Is the financial comparison reproducible? | Sections 1 and 2 identify periods, denominators and assumptions. | Internal exposure data and analyst interviews |
| Does the application handle ambiguous terms? | [Local model tests](14-Live-LLM.md) compare individual prompts, retries and verified actions. | Independently labelled agreements |
| Do extraction repairs transfer to other issuers? | [Issuer study](25-Reliability.md) separates new trials from replays. | Broader coverage of issuers, layouts and scans |
| Can another analyst inspect a review? | [Local walkthrough and tests](26-Release.md) cover sources, scenario changes and exports. | Independent timed user study |

### Open questions before a supervised pilot

- **Product and credit analysts** — Which step takes the most active time, how often do files arrive incomplete, and how many reviews could benefit?
- **Risk** — Which record takes precedence when an amendment conflicts with the register, and which findings require an immediate hold or escalation?
- **Compliance** — Which documents may be processed, retained or shown in a demonstration, and under what controls?

[prospectus]: https://www.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan%20Investor/Informasi%20Obligasi/ocbc-prospektus_2025#page=130
[annual]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Laporan-Tahunan/2025/2025_annual-report-ocbc.pdf#page=189
[purpose]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=135
[june]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-ii-2026-tidak-diaudit.pdf#page=114
[september]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=136
[march]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-i-2026-tidak-diaudit.pdf#page=114
[scope]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=204
[expense]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=176
[maturity]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=137
[segments]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=191
[repricing]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=99
[bi]: https://www.bi.go.id/id/statistik/indikator/BI-Rate.aspx
[nii]: https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/laporan-keuangan-triwulan-iii-2026-tidak-diaudit.pdf#page=101
