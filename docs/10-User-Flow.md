# User flow and interface decisions

## Case review

Select one of four synthetic facilities or 46 registered public reports. Read the action and gaps on **Overview**, inspect the evidence on **Financials**, review the signed obligation or disclosure leads on **Terms**, then open **Scenario**. On **Handoff**, review the memo, add a comment and acknowledge its limitations. Download the text and JSON before changing files. Returning from a sidebar tool preserves the active review within the session.

See the [analyst walkthrough and usability findings](27-Analyst-Experience.md) for the current controls, test results and limits. Use the [integrated walkthrough](24-Integrated-Review.md) for the seven tested paths. The separate tools have their own data registers. Their results do not overwrite the active review.

## Specialist tool · Review desk

**Analyst goal.** Identify the next action for a selected facility. The interface holds the borrower and test date constant while a reviewer inspects a change in lender or pricing.

1. Select a synthetic borrower and lender. The updated heading repeats both identifiers to catch selection mistakes.
2. Select **Verify signed term** with **Auto**. Inspect the extraction in **Model trace**. Changing facility, borrower or prompt clears it. Check the current action, actual ratio, minimum and signed headroom. Incomplete evidence displays a withheld result. No result is interpreted as zero.
3. Inspect the selected agreement and borrower schedule. A competing facility has an explicit exclusion reason. A receipt never substitutes for signed relief.
4. For ND-1, drag the slider, use arrow keys or enter an exact number of basis points. Try **Test limit (+48 bp)** and increase by one step. Current and projected outcomes have separate labels and independent colors.
5. Expand the calculation, inspect the original synthetic record and download the note for human confirmation. The export contains no approval or recommendation to lend.
6. In **Clause lab**, compare strict and inclusive boundaries. Test two limits in one sentence and check that the lab withholds the calculation. This isolated example never changes the export.
7. The research and evaluation views give a reviewer the historical context, test results and a reproducible model error. The service toggle demonstrates how a disabled model would be communicated. It does not simulate an actual external outage.

**Design review.** The first version hid the available cases in a menu and required a slider to distinguish nearby thresholds. Exposed choices and exact presets make switching faster and keyboard accessible. The financial source and clause now sit together. These changes reflect a developer walkthrough, with no external recruiter or bank participation.
