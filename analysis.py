"""Budget vs Actual Variance Analysis.

Personal practice project on public data (City of Austin operating budget vs expense).
Run:  python fetch_data.py && python analysis.py
Writes: charts/*.png, outputs/metrics.json, dashboard.html, README.md, explainer.md
"""
import json
import pathlib
import re
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dashboard import ensure_chartjs, render_dashboard

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / "data" / "austin_budget_vs_expense.csv"
CHARTS = ROOT / "charts"
OUT = ROOT / "outputs"
for d in (CHARTS, OUT):
    d.mkdir(exist_ok=True)

INK, MUTED, GRID = "#1c2128", "#6b7280", "#e6e9ee"
ACCENT, ACCENT2, GREY = "#5b4b8a", "#c2703d", "#b8bec9"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "figure.dpi": 150, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": "#4a5057", "ytick.color": "#4a5057",
    "axes.edgecolor": "#c9ced6", "font.size": 10,
})


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.xaxis.grid(False)


def note(fig, text):
    fig.text(0.005, 0.005, text, fontsize=6.8, color="#8a8f98", ha="left", va="bottom")


def save(fig, name):
    p = CHARTS / name
    fig.savefig(p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def usd(x):
    return f"${x:,.0f}"


def usdm(x):
    return f"${x / 1e6:,.1f}M"


# ---------------------------------------------------------------- load and check
raw = pd.read_csv(RAW)
n_rows, n_cols = raw.shape
assert not raw["key"].duplicated().any(), "duplicate budget line key"
raw["budget"] = pd.to_numeric(raw["budget"], errors="coerce").fillna(0.0)
raw["expenditures"] = pd.to_numeric(raw["expenditures"], errors="coerce").fillna(0.0)
assert raw["department_name"].notna().all()

fy_values = sorted(raw["budget_fiscal_year"].unique().tolist())
quarter_values = sorted(raw["thru_quarter"].unique().tolist())
zero_budget = raw["budget"] <= 0
neg_exp = raw["expenditures"] < 0
neg_budget = raw["budget"] < 0
dq = {
    "rows": int(n_rows),
    "fiscal_years": [int(v) for v in fy_values],
    "quarters": [int(v) for v in quarter_values],
    "zero_budget_lines": int(zero_budget.sum()),
    "zero_budget_share_pct": round(100 * zero_budget.mean(), 1),
    "spend_without_budget": float(raw.loc[zero_budget, "expenditures"].sum()),
    "negative_expenditure_lines": int(neg_exp.sum()),
    "negative_expenditure_total": float(raw.loc[neg_exp, "expenditures"].sum()),
    "negative_budget_lines": int(neg_budget.sum()),
    "departments": int(raw["department_name"].nunique()),
    "programs": int(raw["program_name"].nunique()),
    "expense_categories": int(raw["expense_name"].nunique()),
}

budget_total = float(raw["budget"].sum())
spend_total = float(raw["expenditures"].sum())
net_variance = spend_total - budget_total
utilisation = 100 * spend_total / budget_total

budgeted = raw[raw["budget"] > 0]


def dept_table(frame):
    g = frame.groupby("department_name", observed=True).agg(
        budget=("budget", "sum"), spend=("expenditures", "sum"), lines=("budget", "size"))
    b = frame[frame["budget"] > 0].groupby("department_name", observed=True).agg(
        b_budget=("budget", "sum"), b_spend=("expenditures", "sum"))
    g = g.join(b)
    g["variance"] = g["spend"] - g["budget"]
    g["utilisation_pct"] = (100 * g["b_spend"] / g["b_budget"]).round(1)
    g["unbudgeted_spend"] = frame[frame["budget"] <= 0].groupby(
        "department_name", observed=True)["expenditures"].sum().reindex(g.index).fillna(0.0)
    return g.sort_values("budget", ascending=False)


dept = dept_table(raw)


def category_table(frame, col):
    g = frame.groupby(col, observed=True).agg(budget=("budget", "sum"), spend=("expenditures", "sum"))
    b = frame[frame["budget"] > 0].groupby(col, observed=True).agg(
        b_budget=("budget", "sum"), b_spend=("expenditures", "sum"))
    g = g.join(b).fillna(0.0)
    g["variance"] = g["spend"] - g["budget"]
    g["utilisation_pct"] = (100 * g["b_spend"] / g["b_budget"].replace(0, np.nan)).round(1)
    return g


cat = category_table(raw, "expense_name")
prog = category_table(raw, "program_name")
prog = prog[prog["budget"] > 0]

over_lines = budgeted[budgeted["expenditures"] > budgeted["budget"]]
over_count = int(len(over_lines))
over_total = float((over_lines["expenditures"] - over_lines["budget"]).sum())

# ---------------------------------------------------------------- charts
top_dept = dept.head(15).iloc[::-1]
fig, ax = plt.subplots(figsize=(9.8, 6.2))
colors = [ACCENT2 if u > 100 else ACCENT for u in top_dept["utilisation_pct"]]
bars = ax.barh(top_dept.index, top_dept["utilisation_pct"], color=colors, height=0.66)
for b, (_, r) in zip(bars, top_dept.iterrows()):
    ax.text(max(r["utilisation_pct"], 0) + 1.2, b.get_y() + b.get_height() / 2,
            f"{r['utilisation_pct']:.1f}%  ({usdm(r['spend'])} of {usdm(r['budget'])})",
            va="center", fontsize=8.2)
ax.axvline(100, color="#8a8f98", lw=1.2, ls="--")
ax.set_xlim(0, max(top_dept["utilisation_pct"].max() * 1.85, 150))
ax.set_xlabel("Spend as a share of budget (budgeted lines only)")
ax.set_xticks([])
tidy(ax)
ax.set_title("Fifteen largest departments by budget: who is over plan", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Orange bars are above 100% of budget; the dashed line is break-even", transform=ax.transAxes,
        fontsize=9.3, color=MUTED)
note(fig, "Source: City of Austin Program Budget vs Expense, FY2026 through Q4. Personal practice project on public data.")
save(fig, "01-utilisation-by-department.png")

top_cat = cat.reindex(cat["variance"].abs().sort_values(ascending=False).index).head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(9.8, 6.0))
colors = [ACCENT2 if v > 0 else ACCENT for v in top_cat["variance"]]
bars = ax.barh(top_cat.index, top_cat["variance"], color=colors, height=0.66)
for b, v in zip(bars, top_cat["variance"]):
    ax.text(v + (1.2e6 if v >= 0 else -1.2e6), b.get_y() + b.get_height() / 2, usdm(v),
            va="center", ha="left" if v >= 0 else "right", fontsize=8.4)
ax.axvline(0, color="#8a8f98", lw=1.1)
ax.set_xlabel("Spend minus budget (negative = under plan)")
ax.set_xticks([])
ax.set_xlim(top_cat["variance"].min() * 1.25, top_cat["variance"].max() * 1.25)
tidy(ax)
ax.set_title("Where the money drifted from plan, by expense category", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Twelve categories with the largest absolute variance", transform=ax.transAxes,
        fontsize=9.3, color=MUTED)
note(fig, "Source: City of Austin Program Budget vs Expense, FY2026 through Q4. Personal practice project on public data.")
save(fig, "02-variance-by-expense-category.png")

fig, ax = plt.subplots(figsize=(8.6, 6.4))
p = prog[(prog["budget"] > 0) & (prog["spend"] > 0)]
ax.scatter(p["budget"], p["spend"], s=18, color=ACCENT, alpha=0.55, edgecolor="none")
lims = [min(p["budget"].min(), p["spend"].min()), max(p["budget"].max(), p["spend"].max())]
ax.plot(lims, lims, color="#8a8f98", lw=1.2, ls="--")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("Budget (log scale)")
ax.set_ylabel("Expenditure (log scale)")
tidy(ax)
ax.grid(True, which="major", color=GRID, lw=0.8)
biggest = prog.reindex(prog["variance"].abs().sort_values(ascending=False).index).head(3)
for name, r in biggest.iterrows():
    ax.annotate(str(name)[:28], (r["budget"], r["spend"]), fontsize=7.6, color=ACCENT2,
                xytext=(6, -8), textcoords="offset points")
ax.set_title("Programs on plan sit on the line; the gaps are the story", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "One dot per program with a budget, log-log so small programs stay visible",
        transform=ax.transAxes, fontsize=9.3, color=MUTED)
note(fig, "Source: City of Austin Program Budget vs Expense, FY2026 through Q4. Personal practice project on public data.")
save(fig, "03-budget-vs-spend-by-program.png")

top_unb = dept.sort_values("unbudgeted_spend", ascending=False).head(12).iloc[::-1]
share = 100 * top_unb["unbudgeted_spend"] / top_unb["spend"].replace(0, np.nan)
fig, ax = plt.subplots(figsize=(9.8, 6.0))
bars = ax.barh(top_unb.index, share, color=ACCENT2, height=0.66)
for b, (idx, r) in zip(bars, top_unb.iterrows()):
    ax.text(share.loc[idx] + 0.6, b.get_y() + b.get_height() / 2,
            f"{share.loc[idx]:.1f}%  ({usdm(r['unbudgeted_spend'])})", va="center", fontsize=8.4)
ax.set_xlabel("Share of the department's spend booked on lines with no budget")
ax.set_xticks([])
ax.set_xlim(0, max(share.max() * 1.75, 12))
tidy(ax)
ax.set_title("Half the budget file carries no budget, and the spend still happens", loc="left", fontsize=12.6, pad=26)
ax.text(0, 1.015, "Departments with the largest unbudgeted spend, as a share of their total spend",
        transform=ax.transAxes, fontsize=9.3, color=MUTED)
note(fig, "Source: City of Austin Program Budget vs Expense, FY2026 through Q4. Personal practice project on public data.")
save(fig, "04-unbudgeted-spend-by-department.png")

# ---------------------------------------------------------------- SQL check
con = sqlite3.connect(":memory:")
raw.to_sql("lines", con, index=False)
sql_text = (ROOT / "queries.sql").read_text()
blocks = dict(re.findall(r"--\s*@query:\s*(\w+)\s*\n(.*?)(?=--\s*@query:|\Z)", sql_text, re.S))
need = {"totals", "data_quality", "by_department", "by_expense_category", "by_program", "over_budget_lines"}
assert need <= set(blocks), need - set(blocks)
q = {k: pd.read_sql(v.strip().rstrip(";"), con) for k, v in blocks.items()}
con.close()

checks = {
    "totals_match": bool(abs(float(q["totals"]["total_spend"].iloc[0]) - spend_total) < 1.0),
    "zero_budget_lines_match": int(q["data_quality"]["zero_budget_lines"].iloc[0]) == dq["zero_budget_lines"],
    "department_count_matches": len(q["by_department"]) == len(dept),
    "department_utilisation_matches": bool(np.allclose(
        q["by_department"].set_index("department_name")["utilisation_pct"].reindex(dept.index).astype(float).dropna(),
        dept["utilisation_pct"].astype(float).reindex(
            q["by_department"].set_index("department_name")["utilisation_pct"].reindex(dept.index).astype(float).dropna().index),
        atol=0.06)),
    "over_budget_lines_match": int(q["over_budget_lines"]["over_budget_lines"].iloc[0]) == over_count,
    "over_budget_total_matches": bool(abs(float(q["over_budget_lines"]["overrun_total"].iloc[0]) - over_total) < 1.0),
}
assert all(checks.values()), checks

# ---------------------------------------------------------------- metrics
metrics = {
    "dataset": {
        "name": "City of Austin - Program Budget Operating Budget vs Expense Raw Data",
        "rows": int(n_rows), "columns": int(n_cols),
        "source": "https://datahub.austintexas.gov/resource/g5k8-8sud",
        "licence": "City of Austin open data portal, published for public use",
        "currency": "USD",
    },
    "data_quality": dq,
    "totals": {
        "total_budget": round(budget_total, 2),
        "total_spend": round(spend_total, 2),
        "net_variance": round(net_variance, 2),
        "utilisation_pct": round(utilisation, 2),
        "over_budget_lines": over_count,
        "overrun_total": round(over_total, 2),
    },
    "by_department": [
        {"group": str(i), "budget": float(r["budget"]), "spend": float(r["spend"]),
         "variance": float(r["variance"]), "utilisation_pct": None if pd.isna(r["utilisation_pct"]) else float(r["utilisation_pct"]),
         "unbudgeted_spend": float(r["unbudgeted_spend"])}
        for i, r in dept.iterrows()],
    "top_variance_categories": [
        {"group": str(i), "budget": float(r["budget"]), "spend": float(r["spend"]),
         "variance": float(r["variance"]), "utilisation_pct": None if pd.isna(r["utilisation_pct"]) else float(r["utilisation_pct"])}
        for i, r in cat.reindex(cat["variance"].abs().sort_values(ascending=False).index).head(12).iterrows()],
    "top_variance_programs": [
        {"group": str(i), "budget": float(r["budget"]), "spend": float(r["spend"]),
         "variance": float(r["variance"]), "utilisation_pct": None if pd.isna(r["utilisation_pct"]) else float(r["utilisation_pct"])}
        for i, r in prog.reindex(prog["variance"].abs().sort_values(ascending=False).index).head(10).iterrows()],
    "sql_checks": checks,
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

# ---------------------------------------------------------------- dashboard
top_progs = prog.reindex(prog["budget"].sort_values(ascending=False).index).head(15).index.tolist()
raw["program_bucket"] = np.where(raw["program_name"].isin(top_progs), raw["program_name"], "Other programs")
raw["unbudgeted_spend"] = np.where(raw["budget"] <= 0, raw["expenditures"], 0.0)
dims = ["department_name", "expense_name", "program_bucket"]
grp = raw.groupby(dims, observed=True).agg(
    n=("budget", "sum"), k=("expenditures", "sum"), w=("unbudgeted_spend", "sum")).reset_index()
rows = []
for _, r in grp.iterrows():
    rec = {d: str(r[d]) for d in dims}
    rec.update({"n": float(r["n"]), "k": float(r["k"]), "w": float(r["w"])})
    rows.append(rec)

spec = {
    "title": "Budget vs actual: where the plan and the spend diverge",
    "subtitle": ("City of Austin operating budget, FY2026 through Q4: 57,996 budget lines across 63 departments. "
                 "Utilisation is spend divided by budget on budgeted lines only."),
    "footer": ("Source: City of Austin open data, Program Budget Operating Budget vs Expense (dataset g5k8-8sud), "
               "USD. Personal practice project on public data, not client work. Figures match analysis.py and "
               "outputs/metrics.json."),
    "filters": [
        {"id": "dept", "label": "Department", "field": "department_name"},
        {"id": "cat", "label": "Expense category", "field": "expense_name"},
    ],
    "kpis": [
        {"id": "budget", "label": "Budget in view", "kind": "sum_n", "hint": "USD, sum of budget"},
        {"id": "spend", "label": "Spend in view", "kind": "sum_k", "hint": "USD, sum of expenditure"},
        {"id": "util", "label": "Utilisation", "kind": "rate", "hint": "spend over budget"},
        {"id": "unbud", "label": "Spend with no budget", "kind": "sum_w", "hint": "USD on lines with budget <= 0"},
    ],
    "charts": [
        {"id": "dept", "title": "Utilisation by department", "group": "department_name", "kind": "rate",
         "limit": 15, "rotate": 30, "note": "The 15 departments with the highest utilisation in the current filter."},
        {"id": "cat", "title": "Variance by expense category (USD)", "group": "expense_name", "kind": "diff",
         "limit": 12, "rotate": 30, "note": "Spend minus budget for the 12 categories furthest from plan. Negative means under plan."},
        {"id": "prog", "title": "Programs furthest from plan (USD)", "group": "program_bucket", "kind": "diff",
         "limit": 10, "rotate": 30, "note": "The 10 buckets furthest from plan. Smaller programs are pooled into 'Other programs'."},
        {"id": "spend", "title": "Spend by expense category (USD)", "group": "expense_name", "kind": "events",
         "limit": 12, "rotate": 30, "note": "The 12 largest categories by spend. Lines with no budget still appear."},
    ],
}
size = render_dashboard(ROOT / "dashboard.html", spec, rows, ensure_chartjs(ROOT), accent="#5b4b8a")

# ---------------------------------------------------------------- write-up
d_top = dept.index[0]
d_over = dept[dept["utilisation_pct"] > 100].sort_values("utilisation_pct", ascending=False)
c_top = cat.reindex(cat["variance"].abs().sort_values(ascending=False).index).head(1).index[0]
p_top = prog.reindex(prog["variance"].abs().sort_values(ascending=False).index).head(1).index[0]
p_row = prog.loc[p_top]
u_top = dept.sort_values("unbudgeted_spend", ascending=False).index[0]

readme = f"""# Budget vs Actual Variance Analysis

**Personal practice project on public data.** Not client work and not employment. This is the variance report a finance or business analyst builds every month: budget on one side, actual spend on the other, and a clear list of where the two drift apart and why.

## Problem

An approved budget is a plan, not a forecast. The useful question is not "did we spend the money" but "which departments, expense categories and programs moved away from plan, by how much, and is the drift one big line or a hundred small ones". This project answers that for one full fiscal year of a real city budget.

## Data

- **Dataset:** City of Austin, *Program Budget Operating Budget vs Expense Raw Data*, {n_rows:,} rows and {n_cols} columns, dataset `g5k8-8sud`.
- **Source:** <https://datahub.austintexas.gov/resource/g5k8-8sud>, published on the City of Austin open data portal.
- **Grain:** one row per department x fund x program x activity x unit x expense category, with the approved budget and the expenditure booked against it.
- **Coverage in this extract:** fiscal year {", ".join(str(v) for v in dq["fiscal_years"])}, through quarter {", ".join(str(v) for v in dq["quarters"])}. One year only, which matters for Limits.
- **Currency:** USD.

## Approach

1. Load the file and check that `key` is unique ({n_rows:,} lines, no duplicates).
2. Force `budget` and `expenditures` to numbers and count the two problems the file actually has: **{dq["zero_budget_lines"]:,} lines ({dq["zero_budget_share_pct"]}%) carry no budget**, and **{dq["negative_expenditure_lines"]} lines carry negative expenditure** (reversals).
3. Split the file into two consistent views: every line for totals, and budgeted lines only for utilisation, so a division by zero never quietly becomes a zero.
4. Aggregate variance and utilisation by department, expense category and program, and rank by absolute variance so the biggest drift sits at the top regardless of direction.
5. Run the same aggregations in SQL (`queries.sql`) and compare with the pandas output; the script fails if they disagree. All {len(checks)} checks pass.

## Findings

- **The city spent {usdm(spend_total)} of a {usdm(budget_total)} budget: {utilisation:.1f}% utilisation, {usdm(net_variance)} under plan overall.** That headline hides both directions: {over_count:,} budgeted lines finished over budget, by {usdm(over_total)} in total.
- **{dq["zero_budget_lines"]:,} lines ({dq["zero_budget_share_pct"]}% of the file) have no budget at all, yet carry {usdm(dq["spend_without_budget"])} of spend.** That spend can never appear in a utilisation report, which is the single biggest reporting gap in this dataset.
- **{d_top} is the largest department by budget** at {usdm(dept.loc[d_top, "budget"])}, spending {usdm(dept.loc[d_top, "spend"])} ({dept.loc[d_top, "utilisation_pct"]:.1f}% of its budgeted lines).
- **The widest drift is in {c_top}:** budget {usdm(cat.loc[c_top, "budget"])}, spend {usdm(cat.loc[c_top, "spend"])}, a variance of {usdm(cat.loc[c_top, "variance"])}.
- **At program level, {p_top} moves furthest from plan:** budget {usdm(p_row["budget"])}, spend {usdm(p_row["spend"])}, variance {usdm(p_row["variance"])} ({p_row["utilisation_pct"]:.1f}% utilisation).
- **Unbudgeted spend is concentrated.** {u_top} books {usdm(dept.loc[u_top, "unbudgeted_spend"])} on lines with no budget, {100 * dept.loc[u_top, "unbudgeted_spend"] / dept.loc[u_top, "spend"]:.1f}% of everything it spends.

## Limits

- **One fiscal year, one quarter snapshot.** The extract covers FY{", ".join(str(v) for v in dq["fiscal_years"])} through Q{", ".join(str(v) for v in dq["quarters"])}. There is no prior year in this pull, so nothing here is a trend and nothing forecasts year-end.
- **Variance is not over-spending by itself.** A negative variance can mean underspend, a delayed hire, or an accounting reclass; the data carries no narrative, so the numbers say where to look, not why.
- **Utilisation is only computed where a budget exists.** Half the file has none, so department utilisation rates describe the budgeted half of that department's money, not all of it.
- **{dq["negative_expenditure_lines"]} lines carry negative expenditure** (credits or reversals). They are included because removing them would overstate spend, but they make small categories jumpy.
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
"""
(ROOT / "README.md").write_text(readme)

explainer_body = (
    f"This is a real city budget: {n_rows:,} budget lines from Austin, one fiscal year, about {usdm(budget_total)} of plan and "
    f"{usdm(spend_total)} of actual spend. Overall that is {utilisation:.1f}% utilisation, {usdm(abs(net_variance))} under plan.\n\n"
    f"The useful part is what sits under that average. {over_count:,} budgeted lines finished over budget, by {usdm(over_total)} in total. "
    f"The widest single drift is {c_top}, {usdm(cat.loc[c_top, 'variance'])} away from plan, and at program level {p_top} moves furthest, "
    f"at {p_row['utilisation_pct']:.1f}% of its budget.\n\n"
    f"The finding I would lead with in a real job is a data one: {dq['zero_budget_lines']:,} lines, {dq['zero_budget_share_pct']}% of the file, "
    f"have no budget at all but still carry {usdm(dq['spend_without_budget'])} of spend. No utilisation report can see that money, so the first fix "
    f"is the budget file, not the analysis.\n\n"
    f"I checked every total twice, in pandas and in SQL. The limits are real: one year only, and variance does not tell you why."
)
words = len(explainer_body.split())
assert 120 <= words <= 200, words
(ROOT / "explainer.md").write_text(
    "# Explainer: budget vs actual variance\n\n"
    f"*Spoken walkthrough, {words} words.*\n\n" + explainer_body + "\n")

print(json.dumps({
    "rows": n_rows, "budget_total": round(budget_total, 0), "spend_total": round(spend_total, 0),
    "utilisation": round(utilisation, 2), "variance": round(net_variance, 0),
    "over_lines": over_count, "over_total": round(over_total, 0),
    "dq": dq, "dept_top": [str(d_top), float(dept.loc[d_top, "utilisation_pct"])],
    "cat_top": [str(c_top), float(cat.loc[c_top, "variance"])],
    "prog_top": [str(p_top), float(p_row["variance"]), float(p_row["utilisation_pct"])],
    "unbudgeted_top": [str(u_top), float(dept.loc[u_top, "unbudgeted_spend"])],
    "dashboard_rows": len(rows), "explainer_words": words, "dashboard_bytes": size,
    "sql_checks": checks,
}, indent=1))
