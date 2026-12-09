# Budget vs Actual Variance Analysis

Personal practice project on public data. Not client work, not employment.

The finding that surprised me is a reporting gap, not a variance. Half the lines in this file carry no budget at all, and they still carry spend: 28,473 lines, 49.1% of the file, $175.0M. Any utilisation report built on this dataset silently drops that money, because you can't divide by a budget that isn't there.

## The numbers

The city spent $7,762.5M of a $8,104.7M budget. That's 95.8% utilisation and $-342.2M under plan overall.

The headline hides both directions. 7,204 budgeted lines finished over budget, by $399.9M in total. Under plan on the whole and over on seven thousand lines is normal for a budget this size, but it means the headline is useless on its own.

Austin Energy is the biggest department by budget: $1,387.4M, spending $1,320.6M, which is 90.0% of its budgeted lines.

The widest single drift is Regular wages - full-time. Budget $1,096.1M, spend $812.6M, variance $-283.5M.

By program, Support Services moves furthest from plan: $535.4M budget, $463.0M spend, $-72.4M variance, 74.2% utilisation.

Unbudgeted spend isn't spread evenly either. Enterprise Debt Svc & Reserve books $55.0M on lines with no budget, 9.9% of everything it spends.

## What's in the file

City of Austin, *Program Budget Operating Budget vs Expense Raw Data*: 57,996 rows, 19 columns, dataset `g5k8-8sud` on the city's open data portal (<https://datahub.austintexas.gov/resource/g5k8-8sud>). One row per department x fund x program x activity x unit x expense category, with the approved budget and the expenditure booked against it. Fiscal year 2026, through quarter 4, USD.

Two data problems worth naming before any analysis: 28,473 lines (49.1%) carry no budget, and 851 lines carry negative expenditure, which are credits or reversals.

## Steps

Checked `key` is unique (57,996 lines, no duplicates). Forced `budget` and `expenditures` to numbers. Split the file into two consistent views: every line for totals, budgeted lines only for utilisation, so a division by zero never quietly becomes a zero. Aggregated variance and utilisation by department, expense category and program, ranked by absolute variance so the biggest drift sits at the top whatever its direction.

Then the same aggregations in SQL (`queries.sql`), compared with the pandas output. The script fails if they disagree. All 6 checks pass.

## Running it

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib. `analysis.py` writes the four charts, `dashboard.html` and this README from `outputs/metrics.json`; `queries.sql` has the six queries behind the findings. The dashboard embeds Chart.js and opens offline, with department and expense-category filters over the same aggregates. `explainer.md` is a 150-word walkthrough.

## Limits

One fiscal year, one snapshot at Q4. No prior year in this pull, so nothing here is a trend and nothing forecasts year-end.

Variance is not overspending by itself. A negative variance can be underspend, a delayed hire, or an accounting reclass. The data carries no narrative, so these numbers say where to look, not why.

Utilisation only exists where a budget does. With half the file having none, a department's utilisation rate describes the budgeted half of its money, not all of it. That's why the $175.0M gets its own line in the findings.

The 851 lines with negative expenditure stay in, because dropping them would overstate spend. They do make small categories jumpy.

Budgets are as published. Re-appropriations and amendments during the year aren't visible here.
