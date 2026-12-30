# Document intelligence · Public disclosures

## Question and scope

Which lender and borrower does this ratio apply to, and where can the reviewer verify it? One PDF may name the lender dozens of times in cash balances, security notes and debt schedules. A highlighted threshold is useful only if the reviewer can trace it to the correct section. The evidence view reads six public financial statements from five issuer groups. These are dated issuer disclosures. They do not establish a signed loan condition, an active waiver, a breach or a lending decision.

## Source register

Physical PDF page numbers start at one. The two IRRA editions stay in the same group. The [manifest](../data/filings/manifest.json) pins the public URLs and snapshot digests. A clean download reproduced all six digests at verification time. Access may change.

| Filing | Period end | Layout | Positive queries | PDF pages |
|---|---|---|---:|---|
| S01 · Itama Ranoraya | 2025-12-31 | parallel | 5 | [p. 60](https://iris.co.id/public/file_web_itama/Laporan-Keuangan-PT-IRRA-31-Desember-2025.pdf#page=60) |
| S02 · Itama Ranoraya | 2026-06-30 | parallel | 5 | [p. 56](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW2/IRRA/Revisi%20Laporan%20Keuangan%20IRRA%20Kuartal%20II%202026.pdf#page=56) · [p. 57](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW2/IRRA/Revisi%20Laporan%20Keuangan%20IRRA%20Kuartal%20II%202026.pdf#page=57) |
| S04 · Surya Pertiwi | 2025-12-31 | parallel | 8 | [p. 91](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/SPTO/SPTO-Financial-Report-FY25.pdf#page=91) · [p. 93](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/SPTO/SPTO-Financial-Report-FY25.pdf#page=93) · [p. 96](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/SPTO/SPTO-Financial-Report-FY25.pdf#page=96) |
| S05 · Panca Budi Idaman | 2026-09-30 | narrative | 3 | [p. 110](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW3/PBID/FinancialStatement-2026-III-PBID.pdf#page=110) |
| S06 · Jakarta Setiabudi Internasional | 2025-12-31 | table | 11 | [p. 109](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/JSPT/LK-JSPT-Dec%202025.pdf#page=109) · [p. 110](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/JSPT/LK-JSPT-Dec%202025.pdf#page=110) |
| S07 · Chitose Internasional | 2024-12-31 | parallel | 6 | [p. 70](https://www.chitose-indonesia.com/downloads/2%29Informasi%20Investor/3.Laporan%20Keuangan/1.Laporan%20Keuangan%20Tahunan/Laporan%20Keuangan%2031%20Desember%202024.pdf#page=70) · [p. 71](https://www.chitose-indonesia.com/downloads/2%29Informasi%20Investor/3.Laporan%20Keuangan/1.Laporan%20Keuangan%20Tahunan/Laporan%20Keuangan%2031%20Desember%202024.pdf#page=71) |

- **Itama Ranoraya** · Two lenders appear together on FY2025 page 60. The disclosed DSCR minima are 1.25× for OCBC and 1.10× for CTBC. A shared 2.50× DER cap appears twice. A keyword match can find the right number under the wrong lender. The CTBC compliance descriptions also differ across languages.
- **Surya Pertiwi** · Parent and SPN sections use different definitions. An adjusted current ratio must not silently become an ordinary current ratio.
- **Panca Budi Idaman** · The narrative names PPM and RMIP jointly before moving to another subsidiary. Keep the two parties together.
- **Jakarta Setiabudi** · Several obligors share a table. Waiver text in the status column prompts a document request. The application makes no assumption that a waiver covers all ratios in a row. Page 110 begins with a continuation lacking a fresh lender heading. It is excluded.
- **Chitose** · OCBC and BCA occur on adjacent pages. The Indonesian column extends past the midpoint. A 50% crop can truncate the final characters of a line.

## Experiment sequence

1. [Study 05](Experiment-Log.md#study-05) checks all 693 pages. Of 45 pages mentioning OCBC, only eight also contain one of the search phrases. Thirty-one pages have fewer than 100 extracted characters. No OCR is used. A missing text match is inconclusive.
2. [Study 06](Experiment-Log.md#study-06) compares full-page keyword ranking with issuer-specific reading profiles. On 38 positive queries, the keyword baseline returns the right page first on 34 and within three on 38. The section parser retrieves the expected page, operator and value for all 38, withholding on nine deliberately unsupported combinations.
3. [Study 07](Experiment-Log.md#study-07) runs two prompts on each raw phrase from the selected column or row. The model sees the page ID and the phrase. It never sees the answer key, expected direction or a borrower decision. The simulated retry policy uses paired outputs, with six additional calls and 36 exact matches. E6 alone matches that count with lower tail latency.
4. [Study 08](Experiment-Log.md#study-08) tests a stronger baseline. Even given the correct page, the first candidate with the right metric matches only 33 of 38 questions once lender and borrower are checked. Character offsets return a text match and at least one highlight rectangle in all 38. A matching text layer cannot prove the visual order. The review screen provides a full-page toggle.
5. [Study 09](Experiment-Log.md#study-09) adds the same Indonesian comparison glossary and one format example to E5 after errors on maximum ratios. This is an exploratory intervention.

## How to interpret the scores

The [audit rows](../data/filings/audit.json) contain document, lender, party, metric, physical page, operator and multiple. Null targets mean the supported context cannot substantiate that combination. Positive checks compare decimals numerically. A model response must also be a three-string JSON array matching the supplied page reference. Rejected outputs remain visible and never change the source threshold.

The issuer layouts and passages were inspected before implementation. S06 and S07 measure transfer to different issuers with known layouts. The 47 queries share pages, entities and templates. They are not independent borrowers, a blind holdout or a measure of extraction recall over all bank obligations. One profile explicitly recognizes a joint narrative. The project restricts its scope to reviewed terms and headings. A separate manually inspected Resona example is outside the query set and unavailable in the app.

## Prompt selection

| Prompt | Exact fields | Rejected | Generation p50 | Generation p95 | Tokens in and out |
|---|---:|---:|---:|---:|---:|
| E5 · Compact English instruction | 32/38 | 6 | 2.453 s | 3.113 s | 5,533 |
| E6 · Revised instructions and normalized units | 36/38 | 2 | 2.664 s | 3.181 s | 6,342 |
| E7 · E5 with Indonesian glossary and example | 38/38 | 0 | 3.214 s | 3.572 s | 7,907 |

**Release choice.** E7 is the default for the public tab. It corrected six E5 errors with no observed regression here. Its p50 rose by 761 ms and its total tokens by 43% versus E5. E5 and E6 already matched all 17 transfer questions, so the improvement occurred entirely on familiar issuers. E7 combines a glossary, unit guidance and an example. This experiment cannot isolate which change helped. It ran separately from the counterbalanced E5/E6 trials, so local load may affect timings. All 114 generations used local Qwen3-VL-2B-Instruct on CPU. The E7 cold worker call took 10.85 s. Percentiles use nearest rank on loaded-model generation including tokenization.

The deterministic parser already matched all 38 targeted fields. The model provides a visible second reading on semantically narrow inputs. Its incremental benefit to an analyst remains unmeasured. Prior synthetic Auto experiments address different packets and should not be combined with this score.

[Scorecard](../reports/filings/scorecard.json) · [E5/E6 observations](../reports/filings/llm.csv) · [E7 observations](../reports/filings/language.csv) · [Browser checks](../reports/filings/browser.json)

## Demo sequence

1. Open **PDF evidence**. In Itama Ranoraya FY2025, select OCBC, DSCR and **Verify disclosed term**. The preview highlights the 1.25× term. Open the original PDF to check the surrounding lender heading.
2. Switch to CTBC. The reference stays on page 60 and the disclosed minimum changes to 1.10×. Choose ordinary current ratio. The screen should withhold a result rather than borrow OCBC's value.
3. Choose CTBC DER and open **Advanced settings → Standard reading** (E5). In the recorded run Qwen returned a minimum for a maximum. The screen retained the source and rejected the proposal. Change to **Indonesian filing** (E7) and run again. The matching proposal identifies a 2.50× maximum.
4. Choose Jakarta Setiabudi FY2025, OCBC and Wynncor Bali. Review the highlighted table row and its waiver caveat. Export the compact note with source link and digest. It documents the disclosure only.
5. Open **AI evaluation** to compare generation time and errors. The nine negative controls were stopped by the parser and never sent to Qwen. The model does not get credit for these abstentions.

## System design

```mermaid
flowchart LR
 A[Allowlisted filing] --> B[Check digest]
 B --> C[PDFium text layer]
 C --> D[Column or row selection]
 D --> E[Match party, lender and metric]
 E -->|No unique term| F[Hold for review]
 E -->|One term| G[Source phrase and page highlight]
 G --> H[Optional local Qwen]
 H --> I[Check page, operator and value]
 I --> J[Show match or rejection]
 G --> K[Evidence note]
 J --> K
```

The project reads complete files locally. The approved manifest contains layout metadata and links, with no answer labels. A lock serializes PDFium calls. An in-process cache holds up to six source indexes. The page view matches character offsets in the original and draws transparent rectangles locally. The app resets model state on issuer, lender, borrower, metric or prompt changes. It shows unavailable, rejected and matched readings separately. Analyst caveats are curated or triggered by waiver language in a row. They are not generated legal opinions. There is no automatic transfer into the synthetic calculator.
## Scope and reproducibility

Run `python scripts/fetch_filings.py` from the project root. The command checks existing files, refuses changed content and retrieves missing snapshots into the ignored local directory. It accepts a reviewed document ID as an optional argument. If a source is unavailable, follow the original link in the register. Do not substitute an updated filing for a pinned period. No private documents or credentials are requested.

The [study log](Experiment-Log.md#study-05) and [PDF scorecard](../reports/filings/scorecard.json) preserve the six-filing comparison. Live PDF checks require the verified local filings.

The largest remaining risk is a change of layout, especially a continuation page whose lender heading is missing. The next validation set should be chosen by an independent reviewer after freezing profiles, include scans and new lenders, and label both omitted obligations and incorrect attachments. No production workflow, financial impact or OCR performance has been measured.
