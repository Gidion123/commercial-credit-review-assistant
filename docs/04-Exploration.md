# Development diagnostics · Steps 10–12

I checked the authored targets against the input schedules before writing the baseline. Ten ratios can be recomputed. Two cases require evidence. The 30 reserved cases are excluded. No independent analyst timing was available. These proportions describe a designed test set.

| Diagnostic | Finding | Design decision and regression check |
|---|---|---|
| [Source dependence](../reports/tables/groups.csv) | Five filings represent four issuers. | Keep both IRRA filings together. Suppress material published after review. |
| [Coverage](../reports/tables/coverage.csv) and [counts](../reports/tables/counts.csv) | Withhold a current result for C (group accounts) and K (unknown scale). Five of seven cash-based DSCR packets lack pricing terms. | Require matching scope and units. Test that B still has a current result with no projection. |
| [Ambiguity](../reports/tables/ambiguity.csv) | Four packets have competing wordings. Choosing the first clause fails on G and H. | Filter by entity, lender, facility, availability and effective date. Test a lender change and a signed amendment. |
| [Boundaries](../reports/tables/boundaries.csv) | One of the two additional rate tests changes if rounded first. Strict equality also fails despite zero margin. | Use exact arithmetic and preserve strict operators. Test both 48 and 50 bp. |

I retained full packets for the model. The development set contains at most two candidate clauses per packet. Retrieval adds a risk of dropping one without solving a context limit.

![Unavailable fields per applicable case](../reports/figures/coverage.png)

P means usable, M missing or unusable, NA outside the rate test. A fixed-rate clause counts as known treatment. The denominator for reset terms includes only cash-based DSCR. Candidate counts cover distinct wording, not verified obligations.

![Annual loan rate sensitivity for synthetic case A](../reports/figures/sensitivity.png)

## Portfolio context and alternative explanations

[Sector analysis](../notebooks/credit_review.ipynb) reconciles all six sectors to each of the six published totals in the March, June and September statements. Trading represented 18.92% of gross loans and 36.42% of impaired balances in September. Its impaired share increased 52.39 basis points from June but fell 23.48 basis points from March. Excluding sectors with declines changes the contribution to increases from 45.20% to 44.77%. Services contributed a further IDR 100.37 billion increase.

The window matters. The March-to-September net increase for trading was only IDR 29.975 billion. A change in portfolio mix, consolidation, cures or write-offs could alter these stocks. They do not reveal the cause of impairment or a count of missed obligations.

![Reported sector ratios and change](../reports/figures/sector-context.png)
