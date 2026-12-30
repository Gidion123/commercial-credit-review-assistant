# Can we trust both years on a scanned statement?

**v1.8 · OCR generalization and financial table robustness**

**Decision.** Release Scan lab for analyst inspection of registered public examples. Keep the figures out of lending decisions. PaddleOCR alone and two-reader agreement both returned 22 correct pairs, no incorrect pairs and two holds on this small test. There is no measured accuracy lift over PaddleOCR here. Agreement adds a way to show discrepancies and control when a more expensive vision model runs.

## The review problem

An extra digit in a receivable can distort liquidity analysis. A missing minus sign on an allowance can turn a deduction into an addition. A printed dash may have several meanings. Preserve the mark and ask for clarification before calculating. This is a portfolio study based on public accounts. It cannot establish the frequency, financial loss or priority of these issues at OCBC.

In **Document AI → Scan lab**, try these cases.

| Row | What to check |
|---|---|
| PWK-02 | Tesseract reads IDR 142,556,312,350 for 2024. PaddleOCR and Qwen read the printed IDR 12,556,312,350. The discrepancy is IDR 130 billion. |
| PWK-03 | A stray underscore and a malformed digit group leave only one valid full reading of the allowance. Verify both years manually. |
| PWK-08 | Switch on **Compare all three readers**. Qwen generates 1234567890 twice for a pair of dashes. No pair is proposed. |
| BOM-03 | Inspect parentheses and decimal commas. Open **Check a subtotal across rows** to see how signed components reconcile to current assets. |

![Printed dashes and an unsupported VLM reading](../reports/demo/scan-hold.png)

## Data and protocol

Five previously unused public PDFs provide 40 rows with 80 cells. All five selected pages have zero PDFium text characters and visible scanned table images. Some other pages have native text. No text layers were removed. PDF page numbers below are one-based. The five PDFs are separate from the 50 earlier filings.

| Split | Public report | Page | Periods | Features |
|---|---|---:|---|---|
| Development | [Bogor water company](https://bapperida.kotabogor.go.id/po-content/uploads/26-_Laporan_Keuangan_BUMD_Perusahaan_Daerah_2020.pdf) | 78 | 2020, 2019 | Tilt, decimal commas, dash and depreciation |
| Development | [Tuban oil and gas enterprise](https://tubankab.go.id/files/Transparansi%20Anggaran/Tahun%202023/26-informasi-laporan-keuangan-bumd-perusahaan-daerah-tahun-2023.pdf) | 62 | 2023, 2022 | Income statement, repeated losses and thin rules |
| Blind | [Purwakarta](https://purwakartakab.go.id/uploads/download/4__LK_PDAM_AUDITED_2024.pdf) | 7 | 2024, 2023 | Allowance, faint marks, two dashes |
| Blind | [Lamongan](https://lamongankab.go.id/beranda/arsip-tahunan/portal/LAPORAN_KEUANGAN_BUMD_TAHUN_2023_66d968fe0ae16.pdf) | 11 | 2023, 2022* | Grid, inset text and marked comparative year |
| Blind | [Bombana](https://bombanakab.go.id/storage/upload/ipkd/260824_070200_26.%20INFORMASI%20LAPORAN%20KEUANGAN%20BUMDPERUSAHAAN%20DAERAH.pdf) | 8 | 2023, 2022 | Decimal amounts, note column and negative allowance |

1. Fix the [source list](../data/scan/sources.json) and [split protocol](../data/scan/plan.json). Sample eight pairs per filing. The task starts with analyst-supplied page, row, period, unit and cell rectangles. It measures transcription given the right cells. The earlier [v1.7 benchmark](19-Advanced-Document-Intelligence.md) also required locating rows, so the scores are not directly comparable.
2. Inspect [development image statistics](../reports/scan/eda.csv). Foreground below grayscale 160 covers a median 5.60% of the Bogor cells and 5.21% of the Tuban cells. The Bogor scan occupies only part of its page. A page-area test above 75% initially rejected it, so the EDA check was revised before model selection to require visible raster content and zero native characters, followed by visual inspection.
3. Use the 32 development cells for preprocessing and agreement selection. [Freeze the settings and script hashes](../data/scan/freeze.json) before examining test amounts. Manually transcribe and visually check the test crops. [Lock the 24 reference pairs](../data/scan/lock.json) before inference. Record predictions separately and join labels only for scoring. One annotator performed the labeling and checking. The split is blind by document, without independent double annotation.
4. Keep the scorecard unchanged after inspection. Treat the routing simulation, boundary shifts and arithmetic diagnostics as follow-up analyses. The code and traces are published, so these filings are now regression data.

## Three readers and one decision rule

All readers see the same source rectangles on a 4,480-pixel long-edge grayscale rendering. Locations use a 2,240-unit coordinate system. No reference text enters inference.

- [PaddleOCR English PP-OCRv5 mobile recognition](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/tree/main) uses the [pinned ONNX model](../data/scan/paddle.json), 48-pixel height, padded width and greedy CTC decoding. The recognition component runs alone. No Paddle detector or full-page structure model is scored.
- [Tesseract](https://github.com/tesseract-ocr/tessdata_fast) uses the English fast data, a single-line mode and a numeric character whitelist. It runs on cells after rule suppression and whitespace trimming. Trimming improved development accuracy from 27 to 28 cells. Paddle scored 30 with either setting, so it uses the original crops.
- [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) receives the ordered pair as one image, without OCR text. The fixed [prompt and worker](../lab/scan_worker.py) request a pipe-delimited transcription. Generation is greedy, limited to 46 new tokens on the local CPU. The development batch took 94.15 seconds, the blind batch 131.80 seconds including startup.

Parse Indonesian thousands separators, decimal commas, explicit negatives and balanced parentheses. Distinguish a printed dash from blank or unparseable text. The unit of acceptance is **one complete ordered pair**. Never build an answer from separate votes on each year. On development, two votes yielded 13 correct pairs with zero wrong pairs, versus 11 with unanimity. The lower threshold was locked before the test.

## Blind scorecard

Exact cells include dashes. Exact numbers exclude the two dashes. A wrong pair contains at least one incorrect value in a complete returned pair. Holds include incomplete rows. Raw digit character error rate divides total digit insertions, deletions and substitutions by reference digits. It cannot detect missing signs or invalid punctuation by itself.

| Reader | Exact cells / 48 | Exact numbers / 46 | Correct / 24 | Wrong pairs | Held | Digit CER | p50 / p95 ms per pair |
|---|---:|---:|---:|---:|---:|---:|---:|
| PaddleOCR | 45 | 45 | 22 | 0 | 2 | 0.00% | 31 / 35 |
| Tesseract | 39 | 38 | 17 | 3 | 4 | 1.46% | 19 / 21 |
| Qwen3-VL | 46 | 46 | 23 | 1 | 0 | 4.17% | 5,084 / 5,504 |
| Two of three | 44 | 44 | 22 | 0 | 2 | — | 5,130 / 5,557 |
| Unanimous | 34 | 34 | 17 | 0 | 7 | — | 5,130 / 5,557 |

Reader timings exclude startup, page rendering and UI work. Voting timings sum the three measured reader times. The VLM correctly read every numeric cell yet produced the highest raw digit error rate because it inserted 20 digits into two dashes. Paddle had no digit edits but one otherwise correct allowance carried a leading underscore. The parser rejected it. The gate held the entire pair, including the correct first cell.

The two-vote policy returned **22/24 pairs (91.7% coverage)** with 22/22 correct among returned pairs. Both holds came from Purwakarta. Lamongan and Bombana each had eight correct pairs. All three are water utilities. Only four test cells were negative, two were dashes and none were truly blank. We observed no sign flips or whole-pair swaps. This sample cannot establish a production error rate or performance on private borrower files.

[Machine-readable scorecard](../reports/scan/scorecard.json) · [Every prediction and error](../reports/scan/errors_and_matches.csv) · [OCR traces](../reports/scan/blind_ocr.json) · [Vision traces](../reports/scan/blind_vision.json)

## What changed after the test

**Run Qwen only when it can change a vote.** The two OCR readers agreed on 17 test pairs. Both were incomplete on two, leaving no way to form a majority. Only five needed the VLM. Trace replay preserved all 24 decisions and reduced summed inference time from 123.24 to 26.65 seconds. This is a retrospective estimate, not a measured reduction in analyst time.

**Stress the boundaries.** Shifting both development windows up by six coordinate units reduced correct pairs from 14 to 11 for Paddle and from 12 to 7 for Tesseract. These perturbed cells are excluded from the test scores. Inspect the highlighted source row before trusting a reading.

**Check the math.** Manually mapped signed components reconcile to both printed years for Bombana and Lamongan. Purwakarta net receivables are held because PWK-03 lacks support. A separate sign-loss unit test creates a 2023 Bombana difference of IDR 8,459,023,630.66. No missing number is inferred. An arithmetic match cannot validate the entity, period, completeness of a schedule or offsetting errors.

**Keep the VLM loaded.** The [initial browser run](../reports/scan/browser_before.json) restarted the model for every request. The [persistent worker run](../reports/scan/browser_warmup.json) took 11.0 seconds on first use and 5.43–5.94 seconds on subsequent calls. The [final browser run](../reports/scan/browser.json) included an initial 15.61-second VLM request and 5.43–6.47 seconds for later row requests. OCR-only cases took 0.36–0.87 seconds. These are single-machine click-to-result observations, including app work. The browser tests also verify downloads, stale-state removal, mobile width, a blocked subtotal and a balanced subtotal.

## Reproduction and next study

Follow [local setup](../README.md) for live inference. [Studies 50–56](Experiment-Log.md#study-50) document the comparisons. Inspect the [saved observations](../reports/scan) before reproducing the experiment in a separate working copy.

```bash
CHECK_VISION=1 python -m pytest -q
python scripts/scan_browser.py
```

The [verification record](../reports/scan/verification.json) counts 219 distinct passing tests over two local runs. The model-free archive replay passed 152 tests and skipped 67 optional checks. All 57 notebooks replayed. The [earlier statement and loan-note flows](../reports/scan/previous_workflows.json) also passed in Chrome. The API continues to serve the rules preview. Scan inference runs through Streamlit.

The next study should start from entire unseen pages across multiple sectors. Independently label row and year boundaries, blanks, currencies, scale factors and signs with a second reviewer. Freeze a locator before scoring. Measure localization recall, correct period assignment, signed pair accuracy, incorrect accepted amounts, coverage and verification time per document. Compare against a human-only workflow before claiming business savings.
