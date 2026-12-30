# Live extraction and evidence checks · v1.2

> [Version 1.3](15-Document-Intelligence.md) adds a separate PDF evidence tab. The earlier synthetic review and release decisions below retain their original scope.

**Release decision.** Let a reviewer run Qwen directly on one signed term in the local demo. Keep a deterministic preview and require analyst confirmation. The model produced an exact interpretation on 28 of 30 fresh cases after tuning. The full system verified 25 actions. Five needed review, including two critical escalations. The rules baseline matched 26 actions. There is no demonstrated improvement in action accuracy over rules.

## Why the earlier app used rules

The original reserved experiment evaluated E1 over a larger packet. It supported only 14 of 30 actions, with seven critical rejections. E5 narrowed the task by routing the source first. Before this iteration it had only been tried on 12 development packets and 12 isolated terms. A formatting improvement on familiar examples was insufficient evidence for enabling it. [Historical comparison](11-Release-Decision.md)

## Try the live workflow

1. In **Review desk**, choose Meranti Packaging and Delta Bank. Select **Verify signed term** with **Auto**. Open **Model trace**. Confirm the signed reference, direction and limit against the agreement. DSCR of 1.20× is below 1.25×.
2. Change to Lake Bank. The old extraction disappears. Run again. The model should return S2 and a minimum of 1.10×. Download the note and check the method, source and actual ratio.
3. Switch to Samudra Components. A valid limit cannot make consolidated figures usable for a standalone test. The actual ratio stays withheld.
4. Open **Clause lab**. Compare strict and inclusive boundaries at 1.30×. Try **Multiple limits**. In the browser run, Qwen returned the first of two limits. The validator withheld the calculation. This copy has no effect on the review note.
5. Use **Service checks** to simulate an outage. Recovery clears the old result. Click again for a new inference.

![Rejected partial extraction](../reports/demo/rejection.png)

## Architecture

The selection service checks a local manifest and matches borrower, lender, facility, signature and dates. For one eligible term, the model receives only the term and its reference. The source ID is supplied, so copying it correctly measures format adherence. The worker cannot see the expected action, borrower accounts or answer key through the inference request.

| Component | Responsibility |
|---|---|
| [Local worker](../lab/live_worker.py) | Qwen3-VL-2B-Instruct in text mode, pinned snapshot, CPU float16, greedy decoding, 36 new tokens maximum. E5 requests a flat array. E6 changes the dictionary and example and normalizes percentage and decimal units. |
| [Process client](../src/credit_review/inference.py) | Reuse one process per Streamlit resource. Serialize access, wait up to two seconds for the lock and up to 40 seconds for a worker response per call. Stop a failed process. No hosted inference. |
| [Reconciliation](../src/credit_review/assistance.py) | Independently parse the signed text. Check a three-string array, source, comparison and exact decimal. Auto retries E6 once on a failed E5 proposal when the term is parseable. A timeout, unresolved source or outside-grammar phrase cannot trigger a retry. |
| [Policy](../src/credit_review/policy.py) | Require agreement before using a proposal. Check entity, scope, timing and completeness. Compute with decimal arithmetic. Keep current and stressed findings separate. |
| [Interface](../apps/streamlit_app.py) | Show the verified result or an explicit fallback. Reuse the trace only within one borrower, facility and prompt. A rate change recalculates the scenario. The download includes verified fields and method. Raw untrusted responses stay out of the note. |

The model provides a second reading. A successful proposal is required for the verified label, while the source and deterministic engine supply the values used in calculations. There is no generative credit decision. The API and lightweight Docker image provide the rules preview. Only the local Streamlit setup includes on-demand inference.

## Experimental design

Each set contains 30 original synthetic packets, 10 marked critical, with annual DSCR, current ratio or debt/equity tests. Each packet includes a competing record and a single eligible clause. The scenarios vary lender, borrower, date, amendment, signature, equality, units and evidence availability. Each set has 13 expected continuations, 12 escalations and five requests. There are no unresolved routing cases in these 60 packets. Separate tests cover ambiguous terms.

Borrower names and exact target terms were checked against previous examples. The same author created the packets and labels. Arithmetic checks validated the intended actions before generation. Set A was new for E5, then used for diagnosis and tuning. Set B was locked after tuning, before inference, including hashes of the prompt runner, verifier, calculator, packet file and key. It shares the packet design and author. No independent credit analyst adjudicated the cases. No test measured PDF extraction or bank performance.

| Set and method | Exact triples | Verified correct | Critical rejections | Macro F1 | Generation p50 / p95 |
|---|---:|---:|---:|---:|---:|
| A · [Original E5](../reports/new-E5.json) | 28 | 22 | 2 | .855 | 2.45 / 2.91 s |
| A · [E5 replay with extended verifier](../reports/new-E5-extended.json) | 28 | 28 | 0 | .972 | Same responses |
| A · [E6 with original verifier](../reports/new-E6.json) | 27 | 20 | 3 | .817 | 2.81 / 3.91 s |
| A · [E6 with extended verifier](../reports/new-E6-extended.json) | 27 | 27 | 1 | .958 | Same responses |
| A · [Auto rerun after tuning](../reports/new-Auto-extended.json) | 30 | 30 | 0 | 1.000 | 2.43 / 5.25 s |
| B · [First E5 attempt](../reports/fresh-E5-extended.json) | 27 | 24 | 2 | .909 | 2.51 / 2.97 s |
| B · [Auto including retries](../reports/fresh-Auto-extended.json) | 28 | 25 | 2 | .926 | 2.52 / 4.78 s |

A rejection counts as a miss for the expected class. A legitimate request for missing evidence counts as an issued action. Exact extraction requires all three fields. Replaying a response with a second verifier adds no new observation. On B the E5 row uses the first attempt of each Auto trace. E6 changes preprocessing and wording simultaneously. Their contributions cannot be separated. CPU workloads varied between runs, including concurrent development checks. Latency comparisons are descriptive.

## What failed

**Set A.** The old grammar matched 23 terms and 24 actions. Six terms lay outside the grammar. One inclusive boundary was parsed as strict. E5 reversed a leverage cap and copied a prompt example in place of a percentage. Replaying through the extended verifier increased verified actions from 22 to 28 while leaving both errors blocked. E6 fixed those two but introduced three direction errors. Auto restricted E6 to rejected, parseable terms. It took 32 model calls for 30 reviews. Extended rules alone matched 30 actions after tuning.

**Set B.** The revised grammar still did not recognize four constructions, including language for a lower bound and a gearing ceiling. Three of those four extractions were correct. One additional disagreement involved strict versus inclusive coverage. Two retries recovered one answer. Ten of twelve escalations were verified. All five valid evidence requests were supported. No incorrect continuation passed verification. With only ten critical cases, this provides little evidence about rare real-world errors.

A rules fallback matched the expected action for only one of the five rejected cases. The other four would receive a generic evidence request, including one case requiring escalation. An unverified term needs human triage. Blindly accepting the fallback would obscure this risk. The app is limited to three controlled review packets and four isolated lab variations. No missed case from B was added to the grammar after scoring.

## Latency and verification

Generation includes tokenization and generation for each attempted prompt. The nearest-rank p95 uses observation 29 of 30. On B, worker time including process startup and both calls where needed measured **2.52 s p50 and 5.41 s p95**. The cold call took **9.28 s**. The two retries cost 4.78 and 5.41 seconds of total generation per affected case. The UI reports worker time separately from model time.

[Chrome checks](../reports/live-browser.json) measured 8.49 seconds from first click to verified output and 2.35–2.93 seconds for the eight subsequent checks. [Rate-only updates](../reports/browser-v12.json) took 117 ms at p50 and 211 ms at p95 over 30 switches. These are local, single-user timings. They do not measure analyst productivity.

Use [the prompt comparison](../notebooks/credit_review.ipynb) to recalculate action metrics from the bundled counts. The raw cases, keys and generated test text remain outside the public package. The original run uses [new_e5](../lab/new_e5.py), the alternative uses [paired](../lab/paired.py), and [cascade](../lab/cascade.py) invokes the same extraction function as Streamlit. [Scoring](../lab/compare_live.py) checks digests and never substitutes a fallback for a rejected model answer.

The next investment should test whether analysts can identify unsupported phrases faster with a second reading. Collect separately annotated, authorized examples, including unresolved clauses. Measure completed review time and missed escalations against the same workflow without Qwen. Keep the current demo out of unattended credit operations.
