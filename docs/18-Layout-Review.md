# Following a credit facility through a filing

**Release 1.6 · Analyst evidence review**

A credit analyst can find the right ratio on the wrong facility. Two borrowers in one lender's table can have different limits. The contract introduction might be on the preceding page. This release puts the borrower, creditor, threshold and available agreement reference alongside the original PDF regions. Each result needs confirmation against the executed agreement, reporting scope, test period, amendments and waivers.

## A three-minute review

1. Open **Layout review → Facility trace → F17** and run Qwen. In [AKSI, pp. 62–63](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/AKSI/Final%20Report%20PT%20MSM%20Tbk%20Des%202025-.pdf#page=62), RBT's BNI investment loan has reference 126/BMM/PK-KI/2023. The next page has DER at most 2.5×. Scroll further on that page to see a separate BPD Kalsel agreement. The evidence download preserves both physical pages and the source hash.
2. Compare **B25** and **B27** in [ATIC, p. 93](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW1/ATIC/Anabatic%20Technologies%20Tbk%2031%20Maret%202026.pdf#page=93). UOB spans a group of rows. The DSCR minimum for CTI and subsidiaries is 1.25×. The KPSG, AAB and SMI row shows 1.10×. Treat each row as a group until the agreement confirms its application to an individual company.
3. Inspect **B11** in [VISI, pp. 69–70](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202025/Audit/VISI/2025%20VISI%20Audited%20Report%20Consolidated.pdf#page=69). BCA is named on the preceding page. The subsidiary row uses the 2025 column. Do not substitute the parent, prior year or actual performance.
4. Open **T07** in [ADHI, pp. 97–98](https://idx.id/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan/Laporan%20Keuangan%20Tahun%202026/TW3/ADHI/ADHI%20LK_30%20SEPTEMBER%202026.pdf#page=97). APG and Mandiri match a revolving working-capital line on p. 97 and a DER cap of 250% on p. 98. This is a possible link. The two schedules lack a verified common contract identifier. Review the dates and any subsequent waiver disclosures before using it.
5. Run **H08** to see a conflict held. Switch to **Table inspector → JSMR → p. 117** and change from Kunciran Cengkareng to Marga Sarana Jabar. A single maturity no longer identifies the row. The app withholds the terms.

![An agreement introduction and a separate clause page](../reports/demo/layout.png)

## How the reader works

1. Verify the PDF against the source manifest. Screen the native text for supported financial expressions and include the preceding physical page. A page with only a scanned image or unknown terminology can be missed.
2. Collect glyph boxes using PDFium. Reconstruct words and lines, normalize positions to 0–1000 from the top left and preserve separate language columns. The view renders the PDF for visual checks. This path uses the text layer. OCR remains a separate comparison in Entity check and has no validated table-linking accuracy.
3. Route by visible headers. Group key and value bands, align subsidiary rows under DSCR and DER headings, bind current and comparative years, carry merged lender cells across borrower changes and isolate the financial ratio column from collateral. The table inspector uses six designated pages. Facility trace screens the entire selected PDF.
4. In narrative text, keep scope within one reading column and at most one prior page. Check intervening creditors, subsidiary headings, proximity and syndication wording. Attach an agreement number only when the local introduction contains both parties and a supported identifier. A separate schedule can suggest a link by borrower and creditor. Neither mechanism determines whether a contract is currently enforceable.
5. Retain raw wording and decimal limits. Suppress missing, conflicting or multi-page duplicate candidates before inference. Local Qwen3-VL-2B-Instruct sees a short numbered text list. It selects a metric slot. A mismatched choice holds the result. The deterministic reader owns the value, direction, coordinates and source pages. No public-filing result can populate the synthetic credit decision.

![One maturity and two separately located financial columns](../reports/demo/layout-grid.png)

## Evidence and evaluation

The [main manifest](../data/layout/sources.json) and [additional issuer](../data/layout/extra.json) cover 18 filings and 2,253 physical pages. Nine filings were added in this release. The ten development filings contain 1,219 pages. A preliminary [screen](../reports/layout/eda.csv) found 60 pages with relevant terminology, containing 11,229 reconstructed text segments. The densest had 408. The 40 [table checks](../reports/layout/table_checks.csv) all passed on six inspected pages. They comprise 8 maturities, 16 ratio token checks, 4 holds and 12 form fields including an absent maturity cell. They do not measure general table reconstruction accuracy.

The initial [protocol](../data/layout/protocol.json) freezes the reader before inspection of the seven evaluation issuers. The [label lock](../data/layout/lock.json) records hashes before inference. A correct answer must match the term page, normalized decimal, direction and creditor evidence page. We also checked the vertical bands for proposed terms on the new sources. Matching a page cannot by itself verify the borrower or agreement ID. The issuer roster and requests are supplied. Labels are internally prepared, with no independent banker adjudication.

| Evaluation | Exact / numeric | Wrong proposal | Held numeric | Cross-page exact | Unsupported / controls |
|---|---:|---:|---:|---:|---:|
| Development · previous Qwen reader | 25/39 | 0 | 14 | 2/16 | 0/11 |
| Development · first layout + Qwen | 38/39 | 0 | 1 | 16/16 | 0/11 |
| Seven unseen issuers · previous Qwen reader | 15/26 | 3 | 8 | 0/3 | 0/7 |
| Seven unseen issuers · first layout + Qwen | 13/26 | 0 | 13 | 3/3 | 0/7 |
| Same issuers after repairs · layout only | 26/26 | 0 | 0 | 3/3 | 0/7 |
| Same issuers after repairs · layout + Qwen | 25/26 | 0 | 1 | 3/3 | 0/7 |

**What changed.** The three legacy errors cited p. 69 instead of p. 70 in VISI. All three cross-page questions refer to the same section. The first layout reader avoided these errors but lost coverage on ATIC and ZONE. After inspecting them, we added merged-lender handling and stronger subsidiary headings. The repaired reader recovered 12 additional correct Qwen proposals. Those are regression results. GIAA and UVCR contributed controls only. The test does not establish generalization to other banks, sectors or unseen layouts.

**Model contribution.** The layout parser alone matched all 26 exposed targets after repair. Qwen selected the wrong metric slot for WIKA B05 and the guard rejected it. There is no demonstrated incremental accuracy benefit from Qwen on this sample. A reviewer can inspect the unresolved evidence. In development F07 still has multiple candidate facilities. See [development](../reports/layout/dev_metrics.json), [initial test](../reports/layout/held_metrics.json), [repaired development](../reports/layout/revised_dev.json) and [repaired test](../reports/layout/revised_held.json).

**Additional issuer.** The [frozen follow-up](../data/layout/transfer_protocol.json) found a new failure. On ADHI the first reader returned no proposals against seven original positives. A later source audit corrected T12. The parent BTN entry on p. 98 differs from the subsidiary entries on p. 100. The original [labels](../data/layout/transfer_labels.json), [first scores](../reports/layout/transfer_metrics.json) and [corrected labels](../data/layout/transfer_corrected.json) remain separate. Rescoring gives 0/8 before and [8/8 after](../reports/layout/collateral_metrics.json) adding the collateral-column reader. Five controls stayed held. The two p. 97 schedule links cover four questions. They remain tentative. The [agreement reference check](../reports/layout/agreements.json) covers only two known contracts at AKSI across five questions.

**Runtime.** On the repaired seven-issuer run, the model alone took 1.483 s at p50 and 1.795 s at p95 over 26 calls. [Local browser timings](../reports/layout/browser.json) measure the click until expected text appears, excluding the download. F17 took 7.43 s including startup. The next five Qwen cases took 1.84–2.87 s each. These are single-user observations. Production parsing reads each selected page's geometry once. The repair notebooks kept the earlier double pass for traceability.

## Reproduction and release boundary

Use the [setup guide](../README.md) and the project Conda environment. Run `python scripts/fetch_filings.py --layout` for the verified snapshots. The browser needs the local Qwen worker for eligible proposals. The inspector works with the verified filings alone. No PDF or model weights are bundled.

- Compare [studies 30–37](Experiment-Log.md#study-30) with the [recorded results](../reports/layout). The application does not read reference labels.
- Use the [layout setup](../RESEARCH.md#run-locally) and a separate working copy for live inference. Preserve the original outputs.
- Run `python -m pytest -q` and `python scripts/layout_browser.py` against the local Streamlit server. Offline tests verify references and failure handling. With all PDFs restored, the tests also replay all 96 requests against the serving code, compare the selected regions and exercise both table families.

The next release decision requires previously unseen table schemas, multiple independent cross-page agreements, explicit contract-ID annotations, ambiguous borrower controls and review by a second annotator. Measure incorrect facility assignments, abstention, contract-ID precision, row and column accuracy, reviewer time and model cost separately. No evidence here establishes time savings, loss reduction or readiness for real credit decisions.
