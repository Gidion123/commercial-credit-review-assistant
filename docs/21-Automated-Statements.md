# From a full filing to a two-period credit review

**v1.9 · Automated financial statement understanding**

An analyst wants to compare current assets with current liabilities, check the accounting equation and trace each figure to a dated column. A model can copy every digit correctly and still give a misleading answer by swapping periods, mixing entities or dropping a separate funding category. This study starts with a full registered PDF and ends with five provisional row pairs and a decision to display or withhold the indicative current ratio.

**Release decision.** Offer this as a local portfolio demonstration. Keep the numbers outside the credit decision engine. The first unseen set returned 24 correct pairs out of 30, with six holds. The revised reader returned 20 correct pairs out of 20 on four additional issuers. Grouped page search alone matched the encoder-assisted results. There is no evidence here of a retrieval gain from MiniLM, analyst time savings, reduced defaults or a production error rate at OCBC.

## A three-minute demonstration

1. Open **Document AI → Full report → KLBF**. Analyze the filing. The reader finds pages 5–7. Verify the September 2025 column against December 2024. The comparison spans nine months. The ratio is current assets divided by current liabilities, each from the same date and scale. The displayed 3.850× is 17,995,143,798,669 divided by 4,674,486,147,912 and rounded to three decimals.
2. Select **BIRD → Current liabilities**. The two-line label shows why a reader that trusts only the line with the digits will miss a subtotal. Download the JSON and check the physical page, input hash, selected rows and dates.
3. Select **SMGR → Temporary syirkah funds**. The figures are legible and the additional line helps explain the balance sheet. The date conflicts across the heading and columns. The app withholds the ratio. An analyst should inspect the source and confirm the reporting basis.
4. Run **BSDE** twice with the MiniLM toggle on and off. The page group is unchanged. Use **Page ranking and timing** to distinguish startup cost, model inference and end-to-end response time.

![A date conflict and separate funding category require manual review](../reports/demo/auto-hold.png)

## Model research and design choice

| Candidate | What it adds | Decision |
|---|---|---|
| [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | Similarity between bilingual candidate text and statement or competing-page descriptions | Tested locally with a fixed encoder revision. Retained as an optional comparison. |
| [Microsoft Table Transformer](https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-all) | Predicted grid structure from table images | The [earlier table study](19-Advanced-Document-Intelligence.md) tested it. The current corpus has usable native geometry on every target page. |
| [Docling table options](https://docling-project.github.io/docling/reference/pipeline_options/) and [PaddleOCR PP-StructureV3](https://paddlepaddle.github.io/PaddleOCR/main/en/version3.x/pipeline_usage/PP-StructureV3.html) | Layout, table and OCR pipeline alternatives | Research candidates for image-heavy pages. No performance claim or benchmark against them in v1.9. |
| [PaddleOCR, Tesseract and Qwen3-VL](20-Scan-Robustness.md) | Recover text when pixels are the only usable evidence | Keep the separate Scan lab comparison. The automated path can try bounded Tesseract fallback. A digit-generating model is unnecessary on these native tables. |

The [system design](05-Architecture.md) separates page search from numeric decoding. Scan the entire text layer. Shortlist up to 32 pages with numeric evidence and statement titles or total labels. Contrast shortened headers against two positive and four competing anchors. Add the semantic margin to structural cues and choose a contiguous group of up to four pages. The first 25 pages are eligible for sparse-page OCR only if no strong native candidate is found.

Read positioned text from the selected pages. Derive year anchors, column dates, currency and printed multiplier. Link totals to ordered columns. Reject malformed numeric groups, duplicate rows, mixed reporting scopes and unsupported bases. The current implementation focuses on positive whole amounts, two distinct years, Indonesian and English quarter-end headings, IDR and USD. It does not translate currency or annualize interim figures. The displayed current ratio is an indicative accounting ratio. A facility agreement may use a different definition.

## Sources and label protocol

The study covers 1,980 PDF pages across 14 new public issuer reports. All selected balance-sheet pages use native PDF text. The source links below point to publicly hosted copies on Indo Premier. [Initial manifest](../data/auto/sources.json) and [additional manifest](../data/auto/extra.json) record the SHA-256 digest for each document. The page spans below are evaluation references. They are never supplied to the live selector.

| Set | Report | Sector | PDF pages | Printed basis |
|---|---|---|---|---|
| Development | [ICBP](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/ICBP_Q4_2025.pdf#page=13) | Packaged food | 13–15 | IDR millions |
| Development | [BSDE](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/BSDE_Q4_2025.pdf#page=11) | Property | 11–12 | IDR units |
| Development | [ITMG](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2024/q4/ITMG_Q4_2024.pdf#page=11) | Coal mining | 11–13 | USD thousands |
| Development | [UNTR](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/UNTR_Q4_2025.pdf#page=16) | Heavy equipment | 16–18 | IDR millions |
| First blind | [KLBF](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q3/KLBF_Q3_2025.pdf#page=5) | Pharmaceuticals | 5–7 | IDR units |
| First blind | [BIRD](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/BIRD_Q4_2025.pdf#page=10) | Transport | 10–12 | IDR millions |
| First blind | [SMGR](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/SMGR_Q4_2025.pdf#page=11) | Building materials | 11–13 | IDR millions |
| First blind | [MIKA](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/MIKA_Q4_2025.pdf#page=10) | Hospitals | 10–11 | IDR units |
| First blind | [UNVR](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/UNVR_Q4_2025.pdf#page=4) | Consumer goods | 4–6 | IDR millions |
| First blind | [AALI](https://indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/AALI_Q4_2025.pdf#page=9) | Plantations | 9–10 | IDR millions |
| Transfer | [ISAT](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/ISAT_Q4_2025.pdf#page=11) | Telecommunications | 11–13 | IDR millions |
| Transfer | [TOWR](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TOWR_Q4_2025.pdf#page=14) | Tower infrastructure | 14–16 | IDR millions |
| Transfer | [TPIA](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/TPIA_Q4_2025.pdf#page=12) | Petrochemicals | 12–13 | USD thousands |
| Transfer | [MYOR](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/MYOR_Q4_2025.pdf#page=10) | Food manufacturing | 10–11 | IDR units |

The [plan](../data/auto/plan.json) targeted the first consolidated statement. Four development reports were examined first. Their headers mentioned the statement on 7–11 pages per report. The initial inventory took 30.4 seconds on UNTR because a notes reference triggered OCR across 14 sparse pages. Moving that fallback behind a native candidate check reduced the subsequent search to 0.81 seconds on a warm worker. This is a diagnostic comparison across different runs. The embedded BSDE text also put 2024 amounts first. Both rendered pages showed 2025 on the left. The development labels were corrected from the printed columns before decoding.

The [first freeze](../data/auto/freeze.json) preceded test annotation. The [reference lock](../data/auto/lock.json) preceded inference. A single annotator checked rendered rows and headings. The six test issuers stayed in the denominator. UNVR presented a general statement without an explicit consolidated heading. Its main statement pages and values were scored as printed, with scope eligibility tracked separately. This is a scope exception to the plan. The other five test issuers yielded 24 correct pairs out of 25.

After failure analysis, a [second freeze](../data/auto/fresh_freeze.json) and [second label lock](../data/auto/fresh_lock.json) covered four new issuers. The split is by issuer within public financial filings. It does not establish independence from pretraining, shared templates or audit firms. No second reviewer adjudicated the labels.

## Results

A correct pair needs **both amounts in the correct order, the physical source page, both reporting dates, currency and multiplier**. A hold counts against coverage. The ratio is a separate output with stricter checks. The two blind runs used different versions and are reported separately.

| Run | Target pages found | Correct pairs | Incorrect returned | Pairs held | Ratios available for both dates |
|---|---:|---:|---:|---:|---:|
| First blind run | 16/16 | 24/30 | 0 | 6 | 3/6 filings |
| Same six after revision, replay | 16/16 | 30/30 | 0 | 0 | 4/6 filings |
| Four new filings after revision | 10/10 | 20/20 | 0 | 0 | 4/4 filings |

[First scorecard](../reports/auto/scorecard.json) · [Replay evidence](../reports/auto/blind_revised.json) · [Transfer scorecard](../reports/auto/fresh_scorecard.json) · [Ablation](../reports/auto/ablation.json)

Neither blind run selected an extra page. On the first blind set the first-three-pages baseline found zero target pages. The original keyword threshold found five of 16 and two complete page groups. Both contiguous grouping and grouping with MiniLM found six complete groups. The same two approaches tied on all four new reports. MiniLM altered some individual scores without changing the final selected groups. The result supports a simpler layout-only mode when model cost matters.

### Why figures were held

- **BIRD, page 11.** The first decoder missed current liabilities. The revised rule joins two adjacent bilingual labels only when the preceding line lacks an amount. The result is IDR 1,329,130 million for 2025 and IDR 1,086,281 million for 2024.
- **SMGR, pages 12–13.** The Indonesian heading on page 12 says 30 December while the English heading and both columns show 31 December. Assets exceed conventional liabilities plus equity by exactly 1,700,000 and 2,050,000 in millions of IDR. The separate temporary syirkah funds row accounts for those differences. The application displays that evidence and holds the ratio for an analyst.
- **UNVR, pages 4–6.** The first reader rejected all five pairs because the heading lacked explicit consolidation. The revised reader makes the printed values visible with unconfirmed scope. It cannot certify the reporting perimeter.

![Blue Bird current liabilities span two label lines](../reports/demo/auto-wrap.png)

## Timing and reproducibility

[Chrome measurements](../reports/auto/browser.json) cover 14 filings with semantic ranking and a layout-only repeat of BSDE. The first click took 5.46 seconds including model initialization. The next 13 had a median of 0.845 seconds and p95 of 1.562 seconds. Median encoder time alone was 163 ms. These are one-machine observations across different documents. UI processing and page rendering are included in click-to-result time. There is no comparison to human processing time.

Use the [research setup](../RESEARCH.md#run-locally) for live reading. The [original observations](../reports/auto) exclude PDFs and model weights. Write new observations to a separate working copy.

| Notebook | Purpose |
|---|---|
| [57](Experiment-Log.md#study-57) | Full-page inventory and competing titles |
| [58](Experiment-Log.md#study-58) | Local encoder and page retrieval |
| [59](Experiment-Log.md#study-59) | Printed dates, scale, column order and unlabeled subtotals |
| [60](Experiment-Log.md#study-60) | Frozen first test |
| [61](Experiment-Log.md#study-61) | Post-test error analysis and repairs |
| [62](Experiment-Log.md#study-62) | Second test on fresh issuers |
| [63](Experiment-Log.md#study-63) | Ablation and release audit |

[Verification](../reports/auto/verification.json) recorded 245 passing local tests and one TestClient deprecation warning. In the clean archive, 178 tests passed and 67 optional checks were skipped. All 64 notebooks replayed. The Scan lab regression flow also passed in Chrome.

**Next study.** Recruit a second reviewer. Start from previously unseen, fully scanned filings, restated three-period tables and documents with parent-only supplements. Measure false acceptance of the wrong entity, date, scale and sign before extending this to unrestricted uploads or covenant calculations. The current evidence supports a constrained balance-sheet demonstration only.
