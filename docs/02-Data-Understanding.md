# Data understanding

> [Version 1.3](15-Document-Intelligence.md) adds a separate PDF evidence tab. The earlier synthetic review and release decisions below retain their original scope.

Commercial Credit Review Assistant · Independent research · 27 December 2026

## 04. Read the agreement context before extracting a ratio

I started with [PT Itama Ranoraya Tbk, FY2025, Note 9, PDF page 60 (printed 51)](https://iris.co.id/public/file_web_itama/Laporan-Keuangan-PT-IRRA-31-Desember-2025.pdf#page=60). Both sections concern the same company at 31 December 2025. Each heading determines which obligations belong together.

| Lender heading | Facilities in the section | Minimum DSCR | Maximum DER | Minimum current ratio |
|---|---|---:|---:|---:|
| PT Bank OCBC NISP Tbk | Term loan and bank guarantee | 1.25× | 2.50× | 1.00× |
| PT Bank CTBC Indonesia | Medium-term loan | 1.10× | 2.50× | Not stated here |

**What the source supports.** The OCBC section reports partial fulfilment without identifying a particular failed test. Under CTBC, the Indonesian text reports fulfilment while the English column reports partial fulfilment. Both columns agree on the DSCR threshold. I retain the threshold and flag the status for reconciliation against the agreement and compliance certificate. I cannot establish an actual DSCR, payment default or applicable waiver from these paragraphs.

**Scope decision.** These are historical disclosures about term lending and guarantees. They support a test of lender assignment. They cannot establish the terms of a working capital line, its rate reset mechanics or the prevalence of a problem across OCBC. A disclosure covering several facilities stays at section level until a facility-specific link is established.

**Acceptance criterion.** A change of lender must select the correct threshold and source passage while leaving the supplied borrower figures unchanged. The isolated ratio test and the full credit review have separate outcomes. An unresolved material conflict still needs analyst review.

## 05. Source register

I checked five filings representing four issuer groups. The [source register](../data/research/sources.csv) preserves links, page numbers, dates, revisions and the limits on reuse. For S03 I checked the indexed e-IPO text. For the other four I checked the PDF pages directly. Reporting dates alone do not prove when a filing became public. Unknown publication dates remain blank and exclude these records from historical as-of decisions.

| Record | Observation | Consequence for the review |
|---|---|---|
| S01 and S02 | The revised June 2026 IRRA filing reports fulfilment under OCBC. | Keep both filings together. A later statement cannot resolve a previous test date. |
| S03 | The prospectus repeats the FY2025 table. DSCR uses EBIT divided by interest. Current ratio was 0.92× against 1.00×. It mentions a 6 May 2026 acknowledgement. | Count the table once. Preserve the formula. Verify the letter before attributing any relief. |
| S04 | The subsidiary SPN had a recurring facility with a stated fixed annual rate of 7%. | Keep the parent separate and leave the rate unchanged during the fixed period. |
| S05 | A passage covers PPM and RMIP before shifting to another subsidiary. | Keep the parties attached to each clause and stop at the next heading. |

## 06. Unit of analysis

One obligation belongs to a borrower, lender, facility, covenant, test date and effective version. One review covers all in-scope obligations for a single facility on that date. Extract at obligation level and score the final action at review level. Store the original phrase, unit, scope and source reference with each figure. Bilingual repetitions, rate changes and alternate facility selections do not increase the number of independent reviews.

**Decision.** The sources justify tests of assignment, versioning, definition and evidence quality. They supply no reliable labels for analyst actions or loan performance. I use original synthetic cases for controlled evaluation and keep issuer documents out of the model and demo.
