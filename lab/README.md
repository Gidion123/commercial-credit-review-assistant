# Research utilities

The [research notebook](../notebooks/credit_review.ipynb) compares recorded prompts and verifies the final workflow. The [research guide](../RESEARCH.md) links each experiment to its methods and observations.

For fresh diagnostics, activate `commercial_credit_review`, set PYTHONPATH to src and run the commands below from the root. The destination must be new. These runs keep the original outputs intact.

```bash
export PYTHONPATH="$PWD/src"
python -m lab.replay
python -m lab.prompt_trial /tmp/new-fewshot.jsonl
python -m lab.compact /tmp/new-compact.jsonl E4
python -m lab.compact /tmp/new-array.jsonl E5
```

The [live extraction worker](../docs/14-Live-LLM.md) is optional. The original scoring, freeze and language challenge scripts require private author resources. The files in `frozen_v1/` preserve the original rule and scorer snapshots. Keep repeat trials separate from first-view evaluations.
