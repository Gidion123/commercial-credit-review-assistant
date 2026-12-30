# Development results

First response only. Medians and p95 use nearest ranks, in milliseconds.

| Method | Correct action | Matched clause | Rejected | Median | p95 |
|---|---:|---:|---:|---:|---:|
| E0 | 12/12 | 12/12 | 0 | 0.0149 | 0.1354 |
| E1 | 7/12 | 7/12 | 5 | 4499 | 6337 |
| E2 | 7/12 | 7/12 | 5 | 5227 | 6906 |

| Prompt | Development case | First discrepancy |
|---|---|---|
| E1 | E | wrong comparator |
| E1 | F | wrong comparator |
| E1 | G | wrong source |
| E1 | H | wrong source |
| E1 | L | wrong comparator |
| E2 | E | wrong comparator |
| E2 | F | wrong comparator |
| E2 | G | wrong source |
| E2 | H | wrong source |
| E2 | L | wrong comparator |

A rejected proposal earns no action credit. Correct results after a fallback are excluded. A larger model was outside this comparison.
