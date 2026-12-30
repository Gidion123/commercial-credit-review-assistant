# Reviewing a new borrower’s financial statements

An analyst can bring a public PDF to the workstation without adding the issuer to a register. The review answers three questions. How did liquidity and profitability change? Which numbers still need evidence? How would higher interest affect coverage under explicit assumptions?

## A five-minute review

1. Start the [Python workstation](../README.md#python-workstation). In **Case review**, choose **Upload PDF** or select **Upload statements** from the sidebar. The Docker demo keeps uploads disabled.
2. Choose the [HOKI FY2025 filing](https://www.indopremier.com/xdir/news/LAPORAN%20KEUANGAN/2025/q4/HOKI_Q4_2025.pdf) and press **Read statements**. The optional second PDF is for a loan agreement. Check the legal borrower independently.
3. Verify the reporting entity, consolidation, December year ends, currency, printed units and source pages. HOKI reports consolidated amounts in rupiah. The reader proposes seven of eight pairs. Open **Inspect PDF pages and OCR**, enter physical page **16** and compare the net operating cash flows. Enter **105,951,127,931** for 2025 and **-65,854,436,603** for 2024, then enter **16** as the page. A genuinely unavailable row needs three empty boxes.
4. Confirm the review and select **Analyze verified figures**. The current ratio increased from 1.688× to 1.754× while the net margin fell from −0.5% to −2.9%. Cash generation recovered despite a wider loss. Ask what drove the cash inflow and whether it will recur. Both years had losses, so the operating cash to profit ratio is withheld.
5. Optionally prioritize findings with local Qwen. For a **fictional sensitivity check**, enter total debt 1,000, unhedged floating debt 500, principal due 200, cash interest due 50 and cash available 300 in consistent units. A 100 bp loan rate increase adds 5 annual interest units. Coverage moves from 300 / 250 = 1.200× to 300 / 255 = 1.176×. These assumptions do not describe HOKI's loans. Verify the repricing date, applicable index, caps and hedges before using a real schedule.
6. Open **Review memo**. Review the gaps and your comment, confirm and download both files. The JSON retains the proposed and verified rows, source digests, assumptions and exact memo. The memo identifies each retained pair as confirmed, corrected or manual. Editing the comment invalidates confirmation. Select **Clear upload** and confirm before the next borrower.

## What the system does

| Step | Control |
|---|---|
| [Receive files](../apps/intake_view.py) | One statement and one optional agreement in the active session. The supplied filename never becomes a path. |
| [Read a PDF](../src/credit_review/intake/files.py) | Validate size and PDF markers. Pass bytes through stdin to a short-lived [worker](../src/credit_review/intake/worker.py). Bind page requests to the source digest. Limit runtime, pages, density and dimensions. |
| [Find statements](../src/credit_review/intake/extract.py) | Use PDFium text and positions, search for statements and align consecutive annual columns. Retain physical pages. Tesseract offers first-page leads on scans and optional page transcription. OCR text never fills financial inputs. |
| [Check evidence](../src/credit_review/intake/review.py) | Require paired signed integers, valid pages and a confirmed reporting basis. Check both balance sheets when all three totals exist. Missing evidence or nonpositive denominators suppress affected ratios. |
| Draft findings | Compute ratios and stress in Python. Qwen can order a fixed set of trend sentences. Validate the returned order and fall back if invalid. The model receives neither the PDF nor the analyst's comment. |
| Hand off | Agreement keywords identify pages for review. They cannot establish facility identity, amendments or waivers. Uploaded cases always withhold contract compliance and credit approval. |

**Use public or fictional documents only.** The [Streamlit uploader](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader) sends bytes to the [Streamlit host](https://docs.streamlit.io/knowledge-base/using-streamlit/where-file-uploader-store-when-deleted). Bind the workstation to loopback. The upload path does not write source PDFs into the project or shared cache. Clearing the draft does not erase exported files. Each PDF is limited to 30 MB and 350 pages. Reject encrypted or malformed documents and isolate the financial statement section of long reports. The worker adds resource limits, without malware scanning or an OS security sandbox. A shared service would need stronger isolation, access controls, retention rules and [upload defenses](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

## Evaluation design

The [manifest](../data/intake/sources.json) identifies ten public files and exact revisions. Development began with INDS and DLTA. Their balance sheets start on pages 4 and 9 respectively. DLTA has six sparse pages and INDS has one. Page discovery matters even before comparing numbers. The [notebook](../notebooks/credit_review.ipynb) reproduces this inspection and the saved comparisons.

The [reference grid](../data/intake/gold.csv) covers current assets, current liabilities, total assets, total liabilities, equity, revenue, net profit and operating cash flow. Count a hit only when both signed amounts and the physical page match. Following the [precision and recall definitions](https://docs.cloud.google.com/document-ai/docs/evaluate), divide hits by emitted pairs for precision and by printed pairs for recall. An absent printed total for CAMP is a separate abstention check. A missing printed row must never become a zero.

| Evidence | Files | Exact / emitted | Exact / available |
|---|---:|---:|---:|
| [First reader](../reports/intake/first.json) before fixes | 5 | 16 / 16 | 16 / 39 |
| [Same five after changes](../reports/intake/replay.json) | 5 | 38 / 38 | 38 / 39 |
| [Later files](../reports/intake/fresh.json), strict columns | 3 | 14 / 14 | 14 / 24 |
| Later files, adaptive columns | 3 | 20 / 20 | **20 / 24** |

The first five exposed a page size rejection, spaced year headings and missing comparative columns. Revisions added bounded support for larger pages, wrapped labels, normalized years, net sales labels and paired columns. The replay measures fixes on known cases. The later three issuers were reserved for the revised extractor. The comparison uses the same discovery stage with or without adaptive reading. The extractor SHA-256 for the later run was `066b975761a8ab891008a1f82024e0e306d7fd7c6b187e1aa2159b8698cd90f0`.

| Later issuer | Exact pairs | Manual review |
|---|---:|---|
| HOKI FY2025 | 7 / 8 | Operating cash flow |
| MLIA FY2024 | 7 / 8 | Net profit |
| CEKA FY2025 | 6 / 8 | Revenue and operating cash flow |

The later run returned six additional correct pairs, a 25 percentage point gain in recall. All three files still need human work. Median recorded processing was **817 ms** across three documents. This includes both candidates in the comparison and excludes process startup, upload, page display, manual checks and optional inference. A desktop Chrome run took about 2.45 s from selecting HOKI to the verification form.

**Evidence limits.** One reviewer prepared the numeric references. The evaluation measures first exposure in this project. It cannot establish external independence or model training history. Scores exclude issuer, scope, currency, scale, agreement interpretation, OCR and credit risk. These are December annual comparisons with whole amounts in IDR or USD. Interim statements, other currencies and nonstandard structures need separate validation.

**Browser checks.** The workstation walkthrough covered all ten filings, switching issuers, a corrupt file, a simulated image-only page and an optional fictional agreement. HOKI was checked at 1380 and 390 px, including manual completion and paired exports. The desktop check also exercised OCR and local Qwen. BKDP's printed 2023 totals on pages 15–16 differ by IDR 1. The app blocked analysis. Excluding the disputed equity pair kept the original in JSON, marked the balance incomplete and withheld leverage. Document the discrepancy and request clarification. A simulated scan tests the fallback path only.

## Reproduce

Run from the repository root in the project environment. The first command needs no PDFs. For live replay, use the three later files from the manifest named HOKI_2025.pdf, MLIA_2024.pdf and CEKA_2025.pdf in a separate directory. The worker checks each hash. For the browser test, start the workstation on port 8517 with Chrome installed. Omit the two optional flags if model and OCR assets are unavailable.

```bash
python scripts/evaluate_uploads.py
python scripts/evaluate_uploads.py --folder /path/to/filings
python -m pytest -q tests/test_intake.py
python scripts/upload_browser.py /path/to/filings/HOKI_2025.pdf --model --ocr
python scripts/upload_browser.py /path/to/filings/HOKI_2025.pdf --width 390
```

Further testing should use a second reviewer, additional sectors and original scanned filings. Keep these ten files for regression and freeze the next reader before opening new targets.
