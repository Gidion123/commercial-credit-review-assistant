# Developer guide

The shortest way to understand a review is to follow MP-1 through the application. Then repeat the same steps with MP-2. If both facilities produce the same decision, check the agreement selection before investigating arithmetic.

## Trace a review

| Question | Where to look | What to verify |
|---|---|---|
| Which screen owns the draft? | [Streamlit entry](../apps/streamlit_app.py), [workflow view](../apps/workflow_view.py) | Changing facilities clears the previous case. An edit requires fresh confirmation. |
| Which agreement applies? | [Case state](../src/credit_review/workflow/case.py), [policy](../src/credit_review/policy.py) | Compare facility, legal entity, period and source. Group figures cannot fill a missing subsidiary statement. |
| Why was a proposal rejected? | [Worker](../lab/live_worker.py), [verifier](../src/credit_review/assistance.py) | Compare the reference, operator and limit with the source. Keep the original model result separate from the fallback. |
| Why did the ratio change? | [Financial calculations](../src/credit_review/finance.py) | Check cash flow, debt service, units and the repricing assumption. Keep the signed test separate from a hypothetical scenario. |
| Why was a balance held? | [Filing reader](../src/credit_review/workflow/reader.py), [section parser](../src/credit_review/workflow/sections.py) | Check page number, year, unit and column before accepting a value. A blank cell and a printed zero have different meanings. |
| What leaves the application? | [Handoff](../src/credit_review/workflow/case.py), [workflow tests](../tests) | Compare memo and JSON on the same draft. Both must preserve unresolved items and require analyst review. |

## Change an experiment

1. Write the question and the failure that would change the decision. For extraction, define an exact match before looking at the predictions.
2. Explore in an ignored scratch notebook. Keep the baseline, model version, prompts, retrieval inputs, hardware and latency definition with the results.
3. Separate development issuers from new evaluation issuers. Save predictions before opening the references. After inspecting a failure, use that case for regression testing.
4. Move reusable transformations into `src/credit_review/`. Keep model workers in `lab/` and collection or browser checks in `scripts/`. Add a test for the original failure and a nearby case that must still work.
5. Save new runs under `results/`. Some historical scripts write directly to `reports/`. Run those in a disposable working copy. Publish only reviewed, non-sensitive evidence.
6. Update the [notebook](../notebooks/credit_review.ipynb) when a result changes the analysis. Cite the observation, sample size, failures and decision. Record a new question in the [study log](Experiment-Log.md).

## Verify the change

From the project root, use the same [Conda environment](../README.md#python-workstation) as the application.

```bash
conda activate commercial_credit_review
python -m pytest -q
python scripts/notebooks.py
```

The notebook command uses a new kernel and does not overwrite notebook outputs. For an interactive check, [start Streamlit](../README.md#python-workstation) on port 8517 and run `python scripts/portfolio_browser.py` with Chrome installed. Review the new JSON under `results/portfolio/`. Use fictional cases when demonstrating the app.

### Historical measurements

The original manifests identify the exact source files used in measured runs. Adding docstrings changed file bytes. For affected files, [the source register](../lab/source_versions.json) pairs each measured SHA-256 with the documented revision after comparison of the Python syntax trees with docstrings removed. The [check](../lab/provenance.py) accepts only the exact recorded revision or its specific documented counterpart at the same path. Test data and results still require the original digest.

A further source change breaks the documented pin. Preserve the prior measurement, version the changed method and evaluate it separately. Updating a digest alone provides no evidence about the new method.
