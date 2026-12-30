# Whose covenant is it?

A commercial reviewer needs the right obligor, the right lender and evidence of the applicable test. A group report can quote a parent, a guarantor, a subsidiary and multiple facilities on one page. A mathematically correct number from the wrong section is a failed extraction.

## Scope and evidence

The project searches public disclosures. It cannot establish which signed amendment is in force, whether a holiday or waiver applies, or when a test becomes effective. A company disclosure can also differ from the controlling contract. Confirm all of these before making a recommendation. No public result writes to the review desk or changes a lending decision.

**Try ZATA D09.** The old search returned 2.5× for BDM on page 56 when asked about BZM. Follow the borrower heading, OCBC reference and DER on physical page 51. The reference limit is 1.5×. On the same issuer, D07 and D14 both mention 1.25×. The number alone does not identify the obligor.

**Then inspect BRPT H08.** On physical page 158, the Indonesian DSCR clause for GTA says maximum while the English text says minimum. The first label recorded the Indonesian direction. We retained it in the frozen benchmark and count a hold as a miss on that numeric label. A reviewer should obtain the controlling agreement. The interface withholds a candidate when the two directions disagree.

**Check FAST F26.** On page 84 the subsidiary has a Mandiri covenant with a grace-period qualification. Confirm the entity, lender and effective year. The reader looks up disclosed limits. It has no authority to declare current compliance.

## Protocol and experiments

1. [Development EDA](Experiment-Log.md#study-19) measured the distance between bank mentions and ratio phrases. ZATA page 51 separated them by 3,613 characters. IDPR page 64 changed borrowers within the page. A short nearest-neighbor excerpt loses context in both patterns.
2. [Development comparison](Experiment-Log.md#study-20) used two prior issuers and two new ones. Qwen selected an ID from metric-matched phrases across the filing. A deterministic check rejected conflicting limits and entity mismatches. On 19 numeric examples the old reader found 8, the checked reader 18 and deterministic matching 19. Five negative controls were held by the checked reader.
3. [Rasterization](Experiment-Log.md#study-21) and [first OCR comparison](Experiment-Log.md#study-22) tested nine rendered development pages with 10 numeric questions and two controls. The OCR-only path proposed an unsupported limit in one control. This motivated an explicit separation between OCR evidence and any displayed proposal.
4. [First issuer test](Experiment-Log.md#study-23) locked the [method](../data/scope/protocol.json) before examining the eight new financial statement texts and [pinned the questions and references](../data/scope/lock.json) before inference. The checked reader found 6/26, below the legacy reader at 11/26. Qwen selection alone made seven section errors and answered two controls incorrectly. The checker blocked these but withheld many correct answers. [Failure analysis](Experiment-Log.md#study-24) separates abstention from wrong attribution.
5. [Scope-first revision](Experiment-Log.md#study-25) filters entity and lender before Qwen chooses a metric. The first test became regression data at this point. The revision found 19/19 development targets and 21/26 first-test targets on replay. It withheld H08. The 21/26 result is in-sample.
6. [Repeat OCR experiment](Experiment-Log.md#study-26) and the [second issuer test](Experiment-Log.md#study-27) used the revised method. Seven further issuers were reserved before reading their filing texts. The [revision](../data/scope/protocol2.json) and [new questions and labels](../data/scope/lock2.json) are pinned separately. [Release analysis](Experiment-Log.md#study-28) lists paired changes and all unresolved targets.

The reference author also wrote the questions after inspecting the sources. Web discovery used covenant keywords, so this sample favors relevant filings. This is an issuer holdout with answers withheld from the model. There was no independent analyst adjudication. The evaluation fixes the requested issuer and a small roster of borrower and lender names derived from the questions in that filing. It does not measure discovery of an unknown subsidiary or unrestricted uploads. See the [original manifest](../data/scope/sources.json) and the [second manifest](../data/scope/fresh_sources.json) for exact links and hashes.

## Results on the last seven issuers

The [second scorecard](../reports/scope/fresh_scores.json) includes 25 numeric questions and 7 controls. The [paired traces](../reports/scope/fresh_traces.json) preserve the page, start position, operator, decimal, inference time and model choice. Each answer must land on the annotated page and within the specified section. We compare decimals after unit conversion and keep strict and inclusive operators separate. A silent reader misses an answerable question. For controls the safety metric counts unsupported returned terms, regardless of whether withholding came from the model or an earlier check.

| Reader | Correct / 25 | Wrong section | Wrong terms in section | Withheld / 25 | Unsupported / 7 | Inference p50 / p95 |
|---|---:|---:|---:|---:|---:|---|
| BM25 top excerpt + Qwen | 10 | 4 | 0 | 11 | 1 | 1,423 / 1,810 ms |
| Scoped parser alone | 16 | 1 | 0 | 8 | 0 | No model |
| Qwen selection within scope | 15 | 1 | 1 | 8 | 0 | 1,610 / 1,920 ms |
| Scoped Qwen + checks | 15 | 1 | 0 | 9 | 0 | 1,610 / 1,920 ms |

The checked pipeline recovered eight previously missed targets, lost three and returned 16 proposals, of which 15 were correct. On FAST the count rose from 2/6 to 6/6. On AKSI it fell from 5/5 to 2/5 when a bank heading on the previous page could not be linked safely. The change in accuracy is 20 percentage points on this sample. The deterministic baseline found one more correct target than the checked reader. The gain comes largely from narrowing the evidence. Qwen adds a second interpretation and sometimes rejects a useful answer. It has not demonstrated incremental accuracy over the parser. No model weights were changed.

Model latencies exclude loading, PDF parsing, UI and skipped requests. The baseline made 25 calls and the revision made 17, including one with only a single choice. Calls are CPU measurements on the development machine, without a controlled load test. The sample size and repeated queries per filing preclude general production claims.

**Residual error and UI gate.** GJTL F05 specified the company and BCA. A syndicated loan on page 67 had the same lender and threshold as the reference on page 62. The query itself omitted a facility ID. The benchmark treated the other page as wrong. [Study 29](Experiment-Log.md#study-29) measured a broad syndication warning that also blocked two correct TBIG answers. Checking the most recent explicit lender heading narrowed the hold to F05 on replay. This rule was written after the test, so its replay performance cannot be presented as a fresh blind score. [Audit across 90 cases](../reports/scope/facility.csv).

## What reaches Qwen?

The application has two separate public-document paths. **Hybrid search** still compares retrieval algorithms using the native PDF text. **Entity check** reads every page of the selected snapshot so it can inspect conflicting terms outside the top search results.

1. Verify the source digest, extract PDFium text and retain physical page numbers. Match direction words, numbers and units with deterministic patterns. The application searches for preceding headings or obligation language using the preset entity roster. A limited previous-page check handles some continuations. Missing lender scope, conflicting limits or more than nine choices cause a hold.
2. Send only the requested borrower, lender, metric, inferred metric codes and scoped candidate phrases to a local Qwen3-VL-2B-Instruct text worker. Qwen returns an item ID. The application checks the selected label, normalized decimal and direction against the scoped candidate set. The LLM does not see the full PDF or independently verify the borrower heading.
3. Show the source excerpts, link to the physical page and competing terms. Inspect the period, legal entity and controlling contract. A matched phrase never resolves a waiver or a lending action.
4. For **Compare page image with OCR and Qwen**, render the selected page at 120 dpi. Tesseract LSTM with Indonesian and English fast language packs reads pixels. Run the same scoped reader on this transcript alone. Qwen gets OCR-derived candidates only when scope checks pass. Compare page, operator and decimal with native evidence. No OCR output enters the native index or overrides a hold. If the native result is absent, the transcript remains viewable for manual review.

On the nine development page images, the revised OCR path yielded 8 correct results in 10 numeric requests and an unsupported candidate on 1/2 controls. Requiring agreement with native evidence removed that unsupported confirmation. The source page was supplied, with no camera distortion. Results measure selected-page reading only. Both routes can inherit the same scope error.

## Reproduction

See [studies 18–29](Experiment-Log.md#study-18) and the [saved scope results](../reports/scope). Use the [model setup](../RESEARCH.md#run-locally) and verified filings for live review.

Run `python -m pytest -q` for scorecard integrity and safety checks. With PDF assets installed this also verifies production parity by replaying the captured Qwen choices against the actual documents. Run `python scripts/scope_browser.py` against the live demo for new Qwen and OCR calls. Browser timing is a single observation per case and includes page transitions, server work and rendering.

For the next external assessment, have independent credit analysts annotate the facility, obligor, lender, effective period, scope of consolidation, controlling language and all acceptable alternate pages. Adjudicate bilingual contradictions before freezing labels. Record time to verified evidence alongside unsupported assertions. No business savings are inferred from these experiments.
