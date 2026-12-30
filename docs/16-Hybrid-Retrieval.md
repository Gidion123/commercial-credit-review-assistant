# Which covenant belongs to this borrower?

A lender can appear in several notes to the same financial statements. The units and arithmetic can be right even when the clause belongs to a different subsidiary. This experiment measures how often a reviewer reaches the reference page and how much the reader can safely contribute.

**Release decision** · Keep BM25 as the starting order. Offer five rankings for inspection and two local readers for comparison. Keep every output provisional. None of these candidates enters the synthetic decision engine.

## A two-minute demonstration

1. Open **Hybrid search**, select BAJA and R01, then **Compare retrieval**. Open the original PDF at physical page 38. Inspect the adjacent DER, DSCR and current ratio. Try **Choose a phrase** with Qwen and SmolLM2. Change to **Generate JSON** to see what each model returns without a list.
2. Open **Page image and lightweight OCR**. Compare the original pixels with the Indonesian and English transcript. A decimal comma or a strict inequality deserves a visual check.
3. Choose ZATA and R31. BM25 initially points to page 56 and a 2.5× limit. Choose rank 2 on page 51 and check the 1.5× clause for BZM. Giving the reviewer only the first page could hide the tighter limit. Check the facility heading and the surrounding pages before using it.
4. Switch to R29. Pages 52 and 49 both mention 1.25×. A numerical match alone cannot resolve the obligor. R04 in BAJA illustrates a third issue. A waiver requires reading the scope and dates, so the numeric reader stays off.

These are public issuer disclosures. They establish neither the full terms of an executed facility nor an OCBC control failure. Credit loss reduction and analyst time savings remain unmeasured.

## Reference set and validation

The [source manifest](../data/hybrid/sources.json) pins six new public files with dates, URLs and SHA-256 digests. The [questions](../data/hybrid/queries.json), [answers](../data/hybrid/gold.json) and [integrity record](../data/hybrid/lock.json) are separate. Search runs within the selected issuer and period. Neither worker reads answer labels. A physical PDF page starts at 1 even when the printed note has a different number.

| Split | Issuers | Ratio targets | Waiver pages | Missing metrics |
|---|---|---:|---:|---:|
| Development | BAJA, IDPR, ELPI | 13 | 2 | 3 |
| Test | SMIL, KINO, ZATA | 14 | 2 | 3 |

The 37 questions share just 15 reference pages. An author inspected the filings to construct both prompts and labels. This is an internal reference set, sometimes called silver data. Freezing files protects against accidental changes. It cannot remove wording bias or replace independent adjudication. One relevant page is labeled per positive query. Another useful page can therefore score as a miss. A negative means the requested limit was not established for that scope in the reviewed material.

For an externally defensible gold set, give two credit reviewers separate copies of the [blank worksheet](../data/hybrid/review_template.csv), the questions and the original documents. Hide predictions and current answers. Have them independently record entity, facility, physical page, evidence, direction, units and any competing pages. Record agreement by field, adjudicate disagreements with a third reviewer, document the rationale and freeze a new version. Reserve unseen issuers and naturally written analyst queries for a final blind run. No external review has occurred.

The protocol separates ranking, answer correctness and grounding as described in [Microsoft's RAG evaluation guidance](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rag-evaluators). Reporting residual errors and test limitations follows the measurement approach in [NIST AI RMF 1.0](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf#page=33). These are methodological references. No vendor evaluation service or certification is claimed.

## Retrieval experiment

PDFium extracted 582 physical pages. The [EDA](Experiment-Log.md#study-10) found 21 with fewer than 100 characters. We kept full document scope, split each page into windows of up to 76 words with stride 52 and indexed 4,926 passages. The [encoder](Experiment-Log.md#study-11) uses multilingual MiniLM, masked mean pooling and 384-dimensional normalized vectors, truncated at 128 subword tokens. Search uses exact cosine scoring within a filing. Cold vector builds took 5.9–14.3 seconds per issuer on this machine.

[The ranking experiment](Experiment-Log.md#study-13) compares BM25 (k1 1.5, b 0.75), dense ranking, reciprocal rank fusion (k 20), a multilingual mMARCO MiniLM cross-encoder and three-way rank fusion. Each page gets one rank. The reranker sees up to three passages per page on the top eight hybrid pages, truncated at 224 subword tokens per pair. The best passage sets the page score. Development MRR@10 selected BM25 at 0.967. No reader result influenced this choice.

| Test method | Top 1 | Recall@3 | MRR@10 | nDCG@5 |
|---|---:|---:|---:|---:|
| BM25 | 13/16 | 16/16 | 0.896 | 0.923 |
| Dense | 10/16 | 14/16 | 0.775 | 0.831 |
| Hybrid | 11/16 | 16/16 | 0.833 | 0.876 |
| Rerank | 13/16 | 15/16 | 0.880 | 0.910 |
| Blend | 13/16 | 16/16 | 0.885 | 0.914 |

With one positive page, Recall@3 is the proportion of questions with a hit in the first three. MRR averages reciprocal rank with zero beyond ten. nDCG uses 1/log2(rank + 1) through rank five and zero thereafter. Missing metrics are scored in the reader test. SMIL accounted for 5/5 BM25 first-page hits, KINO 3/3 and ZATA 5/8. Repeated ZATA pages explain all three misses. The results do not establish a universal winner.

Across 37 queries the median / p95 times were 1.21 / 2.23 ms for BM25, 13.98 / 15.73 ms for dense search plus fusion and 219 / 332 ms for reranking plus blending. Total measured search was 231 / 344 ms, excluding index and model loading. The interface runs all five methods together. [Browser measurements](../reports/hybrid/browser.json) include app and rendering overhead, one observation per interaction. They are separate from the kernel timings.

## Two local readers, two different tasks

[Direct generation](Experiment-Log.md#study-14) used the top BM25 window extended by up to 24 words on either side. Each reader received the same context hash, scope, metric and instructions. Greedy text generation used CPU float16 with a 24-token output cap. Qwen3-VL-2B-Instruct operated in text mode. The smaller model was SmolLM2-360M-Instruct. Equal instructions test the same interface. They may favor one model's formatting conventions. No fine-tuning or remote API was used.

| Original test | Valid schema | Page + operator + value | Correct abstention | Unsupported valid limit | p50 / p95 |
|---|---:|---:|---:|---:|---:|
| Qwen | 17/17 | 4/14 | 1/3 | 2/3 | 6.11 / 6.82 s |
| SmolLM2 | 0/17 | 0/14 | 0/3 | 0/3 | 2.21 / 2.82 s |

A response must be an empty array or two quoted strings for operator and decimal. An invalid structure fails even if it contains the right number. SmolLM2's zero unsupported valid limits reflects universal schema failure. R20 illustrates why strict operators matter. Qwen returned strictly above 1.25 where the reference requires at least 1.25. In [source checks](Experiment-Log.md#study-16), five test answers matched a nearby phrase and one still failed the page or field check.

**Post-hoc diagnostics** · After inspecting these errors, we gave each reader a numbered list of up to nine phrases. [Study 17](Experiment-Log.md#study-17) includes a deterministic comparator. The model selects an ID using the metric name. Code checks aliases, units, conflicts and direction. No reader determines legal scope. These runs reuse the test questions and require new data before a performance claim.

| Same 14 numeric targets | Joint match | Wrong candidate | Explicit abstentions on 3 controls |
|---|---:|---:|---:|
| Phrase matching alone | 11 | 3 | 3 |
| Qwen selection | 10 | 3 | 2 |
| SmolLM2 selection | 6 | 2 | 0 |

The rest were withheld or invalid. Neither selector released a candidate on a missing-metric control. Qwen selection took 1.41 / 1.77 seconds at p50 / p95, SmolLM2 0.38 / 0.49. The candidate list performs most of the extraction. Current evidence does not justify relying on an LLM to replace that baseline.

[Study 18](Experiment-Log.md#study-18) found different numeric limits in only one of the three test cases with a wrong first page. Two correct first pages also had competing limits. The UI therefore shows repeated and conflicting phrases with links. No similarity score, matched phrase or warning serves as an approval signal.

## Lightweight OCR

[Study 12](Experiment-Log.md#study-12) rendered 11 pages to pixels and ran Tesseract with the fast Indonesian and English language files. It matched 12/12 short reference spans at 120 dpi and 11/12 at 200 dpi. Median page processing including rendering and initialization took 2.11 and 2.68 seconds respectively. Best-substring character error rates were 0 and 0.24% after whitespace and case normalization. This optimistic measure ignores text outside each reference span.

[Study 15](Experiment-Log.md#study-15) recovered at least 100 characters on 19 of 21 thin pages at 120 dpi. Character yield says nothing about accuracy. Camera images, table cell alignment and full-page error rates remain untested. OCR runs on request, separately from retrieval and financial calculations.

## Reproduce and audit

Follow [local setup](../README.md). The [notebook](../notebooks/credit_review.ipynb) compares saved retrieval results. The [scorecard](../reports/hybrid/scorecard.json) includes the individual methods.

For new inference, use a separate copy with verified PDFs, model weights and OCR dependencies. See [research setup](../RESEARCH.md#run-locally) for the required assets.

The worker caches one reader at a time and serializes requests. This design supports a local demonstration. Concurrent searches can invalidate a pending selection, which requires a new search. No throughput SLA, production access control, portfolio loss estimate or external validation is claimed.
