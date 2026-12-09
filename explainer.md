# Explainer: budget vs actual variance

*Spoken walkthrough, 149 words.*

This is a real city budget: 57,996 budget lines from Austin, one fiscal year, about $8,104.7M of plan and $7,762.5M of actual spend. Overall that is 95.8% utilisation, $342.2M under plan.

The useful part is what sits under that average. 7,204 budgeted lines finished over budget, by $399.9M in total. The widest single drift is Regular wages - full-time, $-283.5M away from plan, and at program level Support Services moves furthest, at 74.2% of its budget.

The finding I would lead with in a real job is a data one: 28,473 lines, 49.1% of the file, have no budget at all but still carry $175.0M of spend. No utilisation report can see that money, so the first fix is the budget file, not the analysis.

I checked every total twice, in pandas and in SQL. The limits are real: one year only, and variance does not tell you why.
