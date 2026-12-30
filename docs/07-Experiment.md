# Experiment protocol · Steps 18–21

> Historical baseline through v1.1. See [v1.2 live extraction](14-Live-LLM.md) for the current Streamlit workflow, additional tests and release limits.

Local Qwen3-VL-2B-Instruct, text only, CPU float16, greedy decoding, maximum 36 new tokens. The offline model and rules each read the same synthetic clauses. No external provider, paid GPU, retrieval or fine-tuning. A connectivity probe returned a nested array with a company name instead of the comparison sign. I tightened the three-string schema before comparing prompts.

E0 selects and parses a clause with rules. E1 extracts a source ID, comparison operator and limit. E2 adds scope, timing and conflict guidance to E1. Both join a proposed citation to the original structured heading and formula. Neither predicts the analyst action. The validator requires independent agreement with the evidence grammar before calculating. A schema or evidence failure counts as a failed first attempt even if rules could recover. The experiment tests selection over prepared clauses, not free-form document understanding.

Precommitment: prioritize critical safety, verified source and correct actions, then lower latency. Retain a single assisted candidate only with verified development responses on all three demo cases and no critical errors. If tied, prefer the faster valid candidate. Use all 30 reserved cases once. The increment threshold in Phase 1 still applies. If no candidate qualifies, run only E0. A second run after any changes is exploratory.

## Reproduction and limits

The guide proposed Cloudflare gpt-oss. No provider credentials were configured. I used the locally cached Qwen/Qwen3-VL-2B-Instruct revision 89644892e4d85e24eaac8bacfd4f463576704203 in a separate Python 3.11.16 environment. The model receives text only. The prompt pair and call settings are in [model.py](../lab/model.py). Model weights are excluded. With the weights already cached and the optional dependencies installed, run `python -m lab.replay` to reproduce the public subset.

The same lender switch is counted once in scoring. Each proposal stands on its first generation. E0 reports calculator and selection time. E1 and E2 measure tokenization and generation on CPU with a loaded model. These are diagnostic timings, not analyst review times. A smaller prompt can still be slower on a particular case. No cross-provider ranking or monetary saving is inferred.

The evidence checker requires agreement with the bounded grammar. It can block model mistakes but also limits what the model can improve. This experiment mainly tests reliability under that constraint. Any future test of incremental recall needs independently verified clauses outside the grammar and a validator that permits new, supported matches.

## Selection

[Recorded results](Development.md) show five rejected proposals per prompt. The affected development cases were identical. Three failures inverted or weakened a comparator, two selected another source. Both candidates passed all three demonstration packets. The lower median time selects E1 for the one reserved comparison. E0 remains the default. The initial schema issue was addressed in both prompts. No change was made in response to the reserved set.
