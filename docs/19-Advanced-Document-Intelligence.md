# Document AI | Release 1.7

**Release decision.** Use the new reader as a source-verification tool. Keep credit decisions separate. In the first locked test, the combined reader recovered one more amount pair than the native baseline and returned one incorrect pair. It also confused current liabilities with total liabilities. The repaired reader handles the original scan, but a follow-up image-only simulation showed limited coverage on new layouts. The project does not establish a general accuracy advantage over v1.6.

## Analyst walkthrough

1. Open **Document AI → Statement verification → MERK**. Run the local reader on the [image-only historical financial statements](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202020/Audit/MERK/Laporan%20Keuangan_31%20Des%202020rev_MERK_06052021.pdf#page=4). Compare the highlighted row with the original on PDF pages 4 and 5. Check the printed unit of thousands of rupiah. Select total equity to inspect the predicted amount columns and three OCR attempts. The 2020 source amounts of 678,404,760 and 266,348,137 give an indicative current ratio of 2.547×. The ratio uses printed financial statement totals and has no authority to establish covenant compliance.
2. Choose **TSPC**. One current-assets pair is missing. A balanced statement cannot repair a missing subtotal. The current ratio stays withheld. In **OMRE**, the additional opening balance creates three date columns. The UI holds the two-period comparison and links to the filing.
3. Open **Loan notes**. In [JARR](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW3/JARR/Laporan%20Keuangan%20Triwulan%203%202026%20PT%20JAR.pdf#page=42), the second investment agreement is introduced on PDF page 42 and the limit appears on page 43. D08 retrieves a DER cap of 2.5×. D06 retrieves 3× for the first agreement on page 41. D09 omits the facility number and produces a conflict. Compare the two agreement IDs before concluding which limit applies.
4. In [JATI](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW2/JATI/FS%20JATI%2030%20Juni%202026.pdf#page=37), the facility refinances an earlier bank. D01–D03 use the loan note on pages 37–38. The subsequent-events disclosure on page 55 repeats the limits. The search confines itself to loan notes. The effective date still requires manual review.

![Live verification of a scanned statement](../reports/demo/statement.png)

## Model research and selection

| Candidate | Role and evidence | Decision |
|---|---|---|
| [Microsoft Table Transformer v1.1 All](https://huggingface.co/microsoft/table-transformer-structure-recognition-v1.1-all) | The checkpoint uses PubTables-1M and FinTabNet.c. It predicts structural regions, including rows and columns. | Tested on CPU using 28,828,619 parameters and pinned safetensors. Whole-page inference avoids hand-labelled crops but may confuse adjacent tables. |
| [Tesseract fast LSTM models](https://github.com/tesseract-ocr/tessdata_fast) | Local Indonesian and English word boxes. [Image preparation guidance](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html) informed scaling and line cleanup. | Tested at 260 DPI for the page and three resolutions for individual amount cells. |
| [Docling](https://docling-project.github.io/docling/reference/pipeline_options/) and [PaddleOCR PP-StructureV3](https://paddlepaddle.github.io/PaddleX/latest/en/pipeline_usage/tutorials/ocr_pipelines/PP-StructureV3.html) | Broader document pipelines combining layout and table recognition with OCR options. | Reviewed as alternatives. No local accuracy or speed ranking is claimed. The isolated structure model made the contribution of OCR and column validation measurable separately. |
| [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) | Existing local worker selects the index of a scoped text phrase. | Tested with the unchanged v1.6 prompt for loan notes. It never invents statement numbers or reads the PDF image in this experiment. |

## Scope and controls

The [original manifest](../data/advanced/sources.json) and [transfer manifest](../data/advanced/extra.json) cover 12 additional PDFs and 1,051 pages. These counts describe sources. Only **26 designated statement pages** were tested for amount extraction. Loan-note search separately screened documents for supported metric terms.

| Stage | Filings | Statement pages | Positive pairs | Purpose |
|---|---|---:|---:|---|
| Development | JATI, JARR, SPK, TEBO | 6 | 20 | Understand failure patterns and select preprocessing |
| Initial test | MERK, ERAA, KAEF, MAPI, TSPC | 14 | 25 | Compare frozen methods before repairs |
| Transfer test | PPRE, OILS, OMRE | 6 | 15 | Test the repaired method on different issuers |

- The scope register supplies PDF pages, dates and printed units. The five targets are current assets, total assets, current liabilities, total liabilities and total equity. A correct pair requires exact decimal equality for both dates on the correct page. A single wrong amount makes the pair wrong. The six scored slots per page include gross profit as an absent-field control. Negative slots are correlated within documents.
- The [study plan](../data/advanced/plan.json), [algorithm freeze](../data/advanced/freeze.json) and [reference lock](../data/advanced/lock.json) record hashes in sequence. Source search snippets and basic PDF inventory were visible before freezing. The evaluation scripts do not receive reference answers for inference. Labels were transcribed or checked against the same public filings by the project author. There was no independent human adjudication. Issuer separation does not exclude affiliations, shared auditors or model pretraining exposure.
- The [transfer plan](../data/advanced/transfer_plan.json) froze the repair before opening the three additional filings. The [transfer lock](../data/advanced/extra_lock.json) records reference and source hashes. Each statement was also scored with native text suppressed. This reuses the same pixels and tests a failure mode. It adds no independent real scans.
- [MERK](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202020/Audit/MERK/Laporan%20Keuangan_31%20Des%202020rev_MERK_06052021.pdf#page=5) has 66 pages with image content and no usable native statement text. [TEBO](https://www.tebokab.go.id/storage/files/Laporan%20Keuangan%20Daerah%20Tahun%202023/26.%20Laporan%20Keuangan%20BUMD_Perusahaan%20Daerah.pdf#page=8) is a different case. Its full-page image has an existing noisy text overlay. The [EDA](../reports/advanced/eda.csv) recorded 1,710 native characters on that page. Counting characters alone would have missed the issue.

## First locked results

| Method | Correct pairs / 25 | Correct cells / 50 | Wrong pair | Held | Unsupported / 59 |
|---|---:|---:|---:|---:|---:|
| v1.6 native boxes with a common row decoder | 16 | 32 | 0 | 9 | 1 |
| Tesseract with broad line removal | 14 | 30 | 5 | 6 | 1 |
| Tesseract with connected-line cleanup | 18 | 37 | 2 | 5 | 1 |
| Cleaned OCR plus predicted grid | 15 | 31 | 2 | 8 | 1 |
| Native and grid-checked OCR | 17 | 34 | 1 | 7 | 1 |

The original v1.6 app did not extract paired balance-sheet totals. The adapted native baseline uses its unchanged PDFium boxes with the same new row decoder. [Study 43](Experiment-Log.md#study-43) reports this controlled comparison. The OCR-only method recovered the most pairs. The grid check lost coverage. The combined method withheld disagreements but still returned a wrong amount when native evidence was absent.

For covenant retrieval, the unmodified v1.6 pipeline and the revised scope reader both achieved **11/12 exact, one hold and zero incorrect proposals on five controls**. The exact match includes lender evidence page, term page, direction and normalized amount. ERAA B01 remained unresolved. KAEF includes tests with future effective dates. Retrieval success says nothing about compliance today. The [development set](../reports/advanced/dev_term_checks.csv) deliberately contains known scope problems. v1.6 held all seven positive requests and the revised method retrieved seven. That improvement did not transfer into a higher aggregate score on [new loan notes](../reports/advanced/blind_term_checks.csv).

## Failure investigation and release checks

**A wrong equity figure.** On MERK page 5, the first OCR pass misread both equity amounts. The corrected path separates the tallest continuous text band from ruling lines inside the model's predicted columns. Tesseract reads each cell at 310, 410 and 520 DPI. Two identical, well-formed readings of the whole pair are required. Signs and parentheses are unsupported and trigger a hold. Repeated OCR with the same engine can share an error. See [the original results](../reports/advanced/blind_final.csv), [first crop attempt](../reports/advanced/scan_votes.json), [narrow crop](../reports/advanced/narrow_votes.json) and [final votes](../reports/advanced/band_votes.json).

**An incorrect liability label.** In [ERAA](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW1/ERAA/FinancialStatement-2026-I-ERAA.pdf#page=13), the row starts with “Jumlah liabilitas” and continues with “jangka pendek”. The repair checks neighbouring labels for current, non-current and attributable amounts. The UI withholds the indicative ratio if a row is missing, the denominator is non-positive or the balance identity fails. The identity can detect some errors without guaranteeing row correctness.

**Exposed replay.** The [repaired replay](../reports/advanced/blind_bands.csv) recovered 24/25 pairs, with one hold and zero wrong or unsupported proposals. This includes all five MERK pairs. Do not use 24/25 as the unseen score.

**Fresh transfer.** On [three additional issuers](../reports/advanced/transfer_results.csv), the native and combined methods both recovered 10/15 pairs with no incorrect proposals. OILS and PPRE contributed five each. OMRE has an additional opening balance, and all five questions were held. With the text layer suppressed, only 2/15 pairs were recovered. That loss is the strongest reason to retain manual verification and require new real scans before any automatic use.

![A facility introduction and covenant on consecutive pages](../reports/demo/numbered-loan.png)

## Runtime and reproducibility

The [locked timing file](../reports/advanced/blind_timing.csv) gives 275 ms median for the vision step across 14 pages. The largest measured model worker peak was 1,210 MiB. [Qwen calls](../reports/advanced/blind_term_checks.csv) took a median 1,369 ms on 11 eligible cases. [Local statement runs](../reports/advanced/runtime.json) took a median 6.279 s per document including model startup, OCR and reconciliation. The [browser observations](../reports/advanced/browser.json) measure click to visible result separately. None of these values is a service-level guarantee.

1. Follow the [local setup](../README.md). Run `python scripts/fetch_filings.py --advanced` and `python scripts/setup_models.py`. The PDF, OCR assets and model weights stay outside the archive.
2. Inspect [studies 38–49](Experiment-Log.md#study-38). Studies 38–42 cover profiling and design, 43–45 the initial test, 46–48 the repairs and 49 transfer.
3. For live review use a separate copy with the project Conda environment, verified PDFs and model assets. Compare new observations with the [recorded results](../reports/advanced).
4. Run `CHECK_VISION=1 python -m pytest -q` with local models and `python scripts/advanced_browser.py` against the running app. The browser covers downloads, repeated OCR, stale results, ambiguous terms, held ratios and a mobile viewport. A separate v1.6 browser check exercises the existing workflow.

**Next decision.** Obtain a second reviewer and a fresh set of genuine image-only financial statements with varied scan quality. Evaluate three-period headers, automatic statement-page detection, signed values and contract attribution before broadening the reader. Report false proposals, coverage, review time and manual corrections by issuer. The demo does not measure default prediction, portfolio impact or analyst time savings.
