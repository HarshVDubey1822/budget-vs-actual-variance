# Budget vs Actual Variance Analysis

**Personal practice project on public data.** Not client work and not employment. This is the variance report a finance or business analyst builds every month: budget on one side, actual spend on the other, and a clear list of where the two drift apart and why.

## Problem

An approved budget is a plan, not a forecast. The useful question is not "did we spend the money" but "which departments, expense categories and programs moved away from plan, by how much, and is the drift one big line or a hundred small ones". This project answers that for one full fiscal year of a real city budget.

## Data

- **Dataset:** City of Austin, *Program Budget Operating Budget vs Expense Raw Data*, 57,996 rows and 19 columns, dataset `g5k8-8sud`.
- **Source:** <https://datahub.austintexas.gov/resource/g5k8-8sud>, published on the City of Austin open data portal.
- **Grain:** one row per department x fund x program x activity x unit x expense category, with the approved budget and the expenditure booked against it.
- **Coverage in this extract:** fiscal year 2026, through quarter 4. One year only, which matters for Limits.
- **Currency:** USD.

## Approach

1. Load the file and check that `key` is unique (57,996 lines, no duplicates).
2. Force `budget` and `expenditures` to numbers and count the two problems the file actually has: **28,473 lines (49.1%) carry no budget**, and **851 lines carry negative expenditure** (reversals).
3. Split the file into two consistent views: every line for totals, and budgeted lines only for utilisation, so a division by zero never quietly becomes a zero.
4. Aggregate variance and utilisation by department, expense category and program, and rank by absolute variance so the biggest drift sits at the top regardless of direction.
5. Run the same aggregations in SQL (`queries.sql`) and compare with the pandas output; the script fails if they disagree. All 6 checks pass.

## Findings

- **The city spent $7,762.5M of a $8,104.7M budget: 95.8% utilisation, $-342.2M under plan overall.** That headline hides both directions: 7,204 budgeted lines finished over budget, by $399.9M in total.
- **28,473 lines (49.1% of the file) have no budget at all, yet carry $175.0M of spend.** That spend can never appear in a utilisation report, which is the single biggest reporting gap in this dataset.
- **Austin Energy is the largest department by budget** at $1,387.4M, spending $1,320.6M (90.0% of its budgeted lines).
- **The widest drift is in Regular wages - full-time:** budget $1,096.1M, spend $812.6M, a variance of $-283.5M.
- **At program level, Support Services moves furthest from plan:** budget $535.4M, spend $463.0M, variance $-72.4M (74.2% utilisation).
- **Unbudgeted spend is concentrated.** Enterprise Debt Svc & Reserve books $55.0M on lines with no budget, 9.9% of everything it spends.

## Limits

- **One fiscal year, one quarter snapshot.** The extract covers FY2026 through Q4. There is no prior year in this pull, so nothing here is a trend and nothing forecasts year-end.
- **Variance is not over-spending by itself.** A negative variance can mean underspend, a delayed hire, or an accounting reclass; the data carries no narrative, so the numbers say where to look, not why.
- **Utilisation is only computed where a budget exists.** Half the file has none, so department utilisation rates describe the budgeted half of that department's money, not all of it.
- **851 lines carry negative expenditure** (credits or reversals). They are included because removing them would overstate spend, but they make small categories jumpy.
- **Budget figures are as published.** Re-appropriations and amendments during the year are not visible here.

## Files

| File | What it is |
| --- | --- |
| `fetch_data.py` | Downloads the raw CSV into `data/` and prints its SHA-256 |
| `analysis.py` | Cleans the data, computes every figure, draws the charts, builds the dashboard and writes this README |
| `queries.sql` | The six SQL queries behind the findings, executed and checked by `analysis.py` |
| `charts/01-utilisation-by-department.png` ... `04-unbudgeted-spend-by-department.png` | The four static charts |
| `dashboard.html` | Self-contained interactive dashboard (Chart.js embedded, works offline) |
| `outputs/metrics.json` | Every number in this README, machine-readable |
| `explainer.md` | 150-word spoken walkthrough for an interview |

## Reproduce

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib. `analysis.py` stops with an assertion error if the SQL and pandas numbers disagree.

## Dashboard

`dashboard.html` embeds Chart.js and opens with no network. The department and expense-category filters recompute the four tiles and four charts from the same aggregates as `outputs/metrics.json`.
