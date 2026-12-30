# Release decision · First-attempt comparison

> Historical baseline through v1.1. See [v1.2 live extraction](14-Live-LLM.md) for the current Streamlit workflow, additional tests and release limits.

**Ship the deterministic workflow for the local synthetic demonstration. Keep model proposals offline.** The active path is limited to pre-segmented clauses, prepared facts and a narrow vocabulary. This is a decision-support demonstration. It is unsuitable for unattended banking decisions.

The reserved set covers 30 separately authored packets and ten critical cases. E1 was frozen after the development comparison. The evaluator retained the first response for each pair. No training or feedback was applied to the reserved cases. The problems, generator structure and answer keys share one author. Familiar templates and a validator based on the same grammar as E0 favor rules. This is a test of consistency on controlled inputs.

| Outcome | Rules E0 | Qwen E1 with validator |
|---|---:|---:|
| Correct actions | 30/30 | 14/30 |
| Complete eligible selections | 28/28 | 14/28 |
| Verified current ratios / required | 23/23 | 11/23 |
| Evidence requests handled | 6/6 | 3/6 |
| Critical cases with no answer | 0/10 | 7/10 |
| False clearances | 0 | 0 |
| Action macro F1 | 1.000 | 0.633 |
| Escalation recall | 11/11 | 4/11 |

Both methods succeeded on 14 packets. Only rules succeeded on 16. The assisted method added zero correct actions. The validator rejected every wrong proposal, so precision among issued actions alone hides the failure to answer. All 30 raw responses had the expected structure, but only 14 selected the exact source, operator and limit. Neither of the two unresolved contracts received the correct model abstention.

E1 took 4.434 s at p50 and 5.726 s at p95 for loaded CPU inference. These numbers exclude analyst work, networking and model startup. The E0 calculation took less than 1 ms on the same inputs. The two methods share a calculator. The 30/30 score is not evidence of real-world accuracy or time savings.

[First-attempt counts](../reports/holdout.json) · [Metrics](../reports/metrics.json) · [Frozen artifacts](../reports/frozen.json)

## What would change this decision

Use an independently annotated collection of unfamiliar document layouts. Assess correct abstention when definitions are incomplete. Compare extraction against a human reference without requiring an exact match to a rules parser. A supervised timing study would then need matched cases and reviewers, the same completion definition and critical-stop controls. No A/B test, production deployment or loss reduction is claimed.
