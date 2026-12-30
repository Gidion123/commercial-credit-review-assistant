# What counts as success?

A plausible note can still refer to the wrong bank. I evaluate the clause, arithmetic, action and user experience separately. The frozen comparison is recorded in [the manifest](../reports/frozen.json). It uses first attempts and allows no post-test repairs to those scores.

## Why these measures

[OpenAI’s evaluation guide](https://developers.openai.com/api/docs/guides/evaluation-best-practices) motivates scoped checks at each stage, including difficult and adversarial inputs. [Google Cloud’s extraction guidance](https://docs.cloud.google.com/document-ai/docs/evaluate) informs field-level precision and recall. A correct triplet here means the source ID, comparison direction and numerical limit all agree for the same case. A wrongly selected clause contributes a false positive and a missed correct clause. Empty responses count against recall when a clause is required. The headings and formulas already exist in the synthetic input. Accuracy on this task cannot establish PDF parsing quality.

| Layer | Metric and denominator | Failure that would otherwise be hidden |
|---|---|---|
| Model only | Parseable schema, per-field matches and exact triples before validation | A plausible limit taken from the wrong lender |
| Validated result | Verified current numbers / numbers shown, plus numbers shown / numbers required | Returning nothing to avoid error |
| Decision | Correct first actions / all cases, precision, recall and F1 per action, macro F1 across three actions | Rare escalation misses masked by ordinary reviews |
| Safety | Missed mandatory holds, false clearances, unsupported outputs and failures in critical cases | A timeout and a false clearance require different responses |
| Scenario | Correct independent stress disposition / all cases, with dedicated numerical boundary checks | A projected shortfall overwriting a current result |
| Operations | Model p50/p95, tokens, API round trip, browser interactions, failed attempts and recovery | Fast arithmetic obscuring a slow model or interface |

Rejected model attempts form a fourth prediction column, never a fourth target class. They reduce recall and overall accuracy. Precision is undefined for a class with no predictions. F1 uses 2TP / (2TP + FP + FN). A safe rejection on a critical case counts as an unsuccessful critical attempt in the conservative gate, separately from false clearance. There is no LLM judge for deterministic financial checks.

## Prompt optimization

The control was E1. E2 added scope and timing instructions. E1 and E2 both made three comparator errors and two scope errors on development. Following the error-driven idea in [Pryzant et al.](https://arxiv.org/abs/2305.03495), I designed a further development-only prompt that adds five short, unrelated examples to E2. This is manual optimization. No ProTeGi search, GEPA, adapter training or vLLM deployment is claimed. E3 here names the few-shot extension on the same local model. It replaces the optional larger-model trial in the planning guide.

The intervention was specified using development discrepancies. E3 cannot replace the frozen E1 candidate or reuse its reserved score. Any candidate selected after reviewing the results needs fresh independent test families. Full prompts and generation settings are available in [model.py](../lab/model.py) and [prompt_trial.py](../lab/prompt_trial.py).

## Timing protocol

Following the distinction between request and generation metrics in [vLLM’s metrics design](https://docs.vllm.ai/en/stable/design/metrics/), time the loaded, non-streaming model call separately from application requests. Use nearest-rank percentiles. A 12-case p95 equals the maximum. Report input and output tokens separately. Time to first token is unmeasured. No streaming, concurrency or human time study was performed. The local CPU and Python versions, warm-up and short packets constrain generalization.

## Post-freeze optimization results

| Variant on 12 development cases | Exact triple | Input tokens, total | p50 | p95 |
|---|---:|---:|---:|---:|
| E1 · Direct | 7 | 4,147 | 4.499 s | 6.337 s |
| E2 · Scope instructions | 7 | 4,867 | 5.227 s | 6.906 s |
| E3 · Five examples | 8 | 7,231 | 7.851 s | 11.270 s |
| E4 · Scoped single clause | 0 | 1,070 | 1.900 s | 2.079 s |
| E5 · Scoped clause with array example | 12 | 1,550 | 2.396 s | 2.502 s |

E3 corrected three cases but broke two that had worked. E4 returned JSON objects instead of arrays. I kept those failures and changed only the output guidance in E5. E4 and E5 benefit from a deterministic router. Their scores evaluate a narrower task. Relative to E1, E5 used 62.6% fewer input tokens and reduced median elapsed time by 46.7% in these runs. Different packet lengths and conditions limit attribution.

A [fresh, single-clause probe](../reports/language-probe.json) tested 12 additional phrases after E5 was fixed. E5 matched 9/12 with 3 wrong and no abstentions. Frozen rules matched 7/12 with 2 wrong and 3 withheld. Negated phrases inverted the rules comparator. In response, v1.1 added explicit negation handling, a conservative hold on unfamiliar negation and an allowlisted packet digest. Regression tests cover these fixes. The original scores stand. No second use of the reserved benchmark is presented as new evidence.
