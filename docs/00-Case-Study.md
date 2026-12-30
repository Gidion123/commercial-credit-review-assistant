# From OCBC Indonesia’s reports to a two-lender credit review

**Gidion Depari · Independent case study**

[Open the local walkthrough](http://127.0.0.1:8517/?start=research) · [View the presentation](../reports/portfolio/From-Filings-to-Credit-Review.pptx) · [Run the application](../README.md#run-locally)

## What changed in the loan book?

I started with the [2025 annual report, pp. 8–9](https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/Laporan-Tahunan/2025/2025_annual-report-ocbc.pdf#page=9). OCBC Indonesia’s gross non-performing loan ratio fell from 2.42% in 2022 to 1.55% in 2024, then rose to 1.94% in 2025. The reversal prompted a narrower question. Which sector should I examine in the next set of disclosures?

The 2026 interim notes report impaired balances by sector. I compared these balances at two dates, keeping them separate from the annual NPL ratio.

| Consolidated balances in IDR million | June 2026 | September 2026 | Change |
|---|---:|---:|---:|
| Impaired trading loans | 1,195,422 | 1,410,517 | +215,095 |
| Impaired loans across all sectors | 3,396,952 | 3,872,876 | +475,924 |

Trading accounted for **45.2% of the net increase** (215,095 ÷ 475,924). Within trading, the impaired share was 4.14% in March, 3.38% in June and 3.91% in September. The reporting group also changed. These balances cannot tell us how many borrowers newly defaulted or whether reviewers missed a warning.

[Unaudited statements and source pages](01-Business-Understanding.md#1b-why-i-chose-commercial-credit-review) · [Six-sector data](../data/research/sectors.csv) · [Sector analysis](../notebooks/credit_review.ipynb)

## Why commercial review?

If the task were to explain earnings pressure, I would start with Consumer Banking. Its pretax profit fell 47.7% in the first nine months of 2026 against the restated comparative period. Business Banking fell 10.7%. For a prototype I wanted a decision I could test against source documents without private customer data.

OCBC’s [2025 prospectus, p. 130](https://www.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan%20Investor/Informasi%20Obligasi/ocbc-prospektus_2025#page=130) describes covenant monitoring. A loan covenant is a condition the borrower agrees to meet. In [Itama Ranoraya’s FY2025 filing, p. 60](https://iris.co.id/public/file_web_itama/Laporan-Keuangan-PT-IRRA-31-Desember-2025.pdf#page=60), two lender sections state different minimum debt service coverage ratios (DSCR). OCBC NISP’s section gives 1.25×. CTBC Indonesia’s gives 1.10×.

A search can return a correct number from the wrong section. **Can the assistant match the requirement to the correct agreement and show what the analyst should do next?** The filing illustrates the ambiguity. It does not establish a specific violation or provide the terms for the fictional test below. [Source analysis](02-Data-Understanding.md)

## A controlled test with one borrower

I used fictional agreements to keep the cash flows fixed while changing the lender. Meranti Packaging has IDR 1,200 million available, principal of IDR 400 million and interest of IDR 600 million. Under these agreements, DSCR is 1,200 ÷ (400 + 600) = **1.20×**.

| Fictional lender | Signed reference | Minimum | Difference | Follow-up |
|---|---|---:|---:|---|
| Delta Bank, MP-1 | S1, p. 1 | 1.25× | −0.05× | Escalate and verify any signed amendment or waiver. |
| Lake Bank, MP-2 | S2, p. 2 | 1.10× | +0.10× | Continue the remaining checks. |

Using Lake’s minimum for Delta would hide the shortfall. In **Portfolio research → Review**, switch lenders. Open the agreement to inspect the full workflow. The application checks the entity, facility and test period. Local Qwen can propose a reference, comparison operator and limit. The verifier checks that proposal against the signed term. Python calculates the ratio with decimal arithmetic. The analyst confirms the evidence before downloading the memo and JSON.

[Example agreements and cash flows](../data/demo.json) · [Review service](../src/credit_review/workflow/case.py) · [Calculator](../src/credit_review/finance.py)

## A separate question about the next reset

OCBC’s September repricing schedule groups loans by the earlier of repricing and maturity. A 79.56% share within three months does not tell us which facilities will experience higher rates. I tested that sensitivity on another fictional borrower, Nusantara Distribution.

ND-1 meets its 1.25× minimum today at 1.300×. A full-year 48 bp increase on a floating balance of IDR 10 billion puts it at 1.250×. At 50 bp, projected coverage is 1.248×. Cash still covers the scheduled payments, but falls IDR 2.5 million short of the covenant requirement. The analyst should request the reset date and a revised forecast while preserving the current finding. [Assumptions and calculations](01-Business-Understanding.md#1d-how-much-room-does-the-borrower-have-before-the-next-rate-reset)

## Did the model improve the decision?

In [30 fresh synthetic cases](../reports/fresh-Auto-extended.json), Qwen’s automatic route extracted 28 terms exactly. The system verified 25 correct actions and held five outputs. Rules matched 26 actions. The verifier supported 10 of 12 expected escalations. A separate critical flag applied to 10 cases, two of which were held. Median worker time was 2.52 seconds and p95 was 5.41 seconds. I kept Qwen optional because the comparison did not show an advantage in verified actions.

The [public filing study](25-Reliability.md) tested a different task. On new issuers, the balance reader tied the baseline at 8/12, gained one match on the next group (7/11 to 8/11), and tied again at 12/15. The later 53/58 came from replaying known reports after repairs. The same researcher handled development and reference transcription.

## What changed for the analyst?

The prototype produces two traceable actions for Meranti and a separate sensitivity finding for Nusantara. It can also withhold a ratio when the accounts cover the wrong entity. It cannot approve a loan, validate OCBC’s internal process or establish that the bank avoided a loss.

A pilot would compare the assistant against a checklist, a register of signed agreements and a calculator. Have independent reviewers adjudicate unfamiliar cases. Count missed escalations and wrong sources first, then measure active minutes through correction and memo confirmation. A material exception incorrectly cleared would stop the trial for investigation. [Pilot criteria](01-Business-Understanding.md#2d-decide-whether-the-assistant-adds-value)
