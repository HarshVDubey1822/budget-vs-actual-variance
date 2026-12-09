-- Budget vs actual: the queries behind every figure in the README.
-- Run by analysis.py against a SQLite copy of the raw CSV; results are checked
-- against the pandas output in the same script.
--
-- Two rules used throughout:
--   * totals count every line, budgeted or not;
--   * utilisation (spend / budget) is only computed on lines with budget > 0.

-- @query: totals
SELECT COUNT(*) AS lines,
       ROUND(SUM(budget), 2) AS total_budget,
       ROUND(SUM(expenditures), 2) AS total_spend,
       ROUND(SUM(expenditures) - SUM(budget), 2) AS net_variance,
       ROUND(100.0 * SUM(expenditures) / SUM(budget), 2) AS utilisation_pct
FROM lines;

-- @query: data_quality
SELECT SUM(CASE WHEN budget <= 0 THEN 1 ELSE 0 END) AS zero_budget_lines,
       ROUND(SUM(CASE WHEN budget <= 0 THEN expenditures ELSE 0 END), 2) AS spend_without_budget,
       SUM(CASE WHEN expenditures < 0 THEN 1 ELSE 0 END) AS negative_expenditure_lines,
       SUM(CASE WHEN budget < 0 THEN 1 ELSE 0 END) AS negative_budget_lines,
       COUNT(DISTINCT department_name) AS departments,
       COUNT(DISTINCT program_name) AS programs,
       COUNT(DISTINCT expense_name) AS expense_categories
FROM lines;

-- @query: by_department
SELECT department_name,
       ROUND(SUM(budget), 2) AS total_budget,
       ROUND(SUM(expenditures), 2) AS total_spend,
       ROUND(SUM(expenditures) - SUM(budget), 2) AS net_variance,
       ROUND(100.0 * SUM(CASE WHEN budget > 0 THEN expenditures ELSE 0 END)
             / NULLIF(SUM(CASE WHEN budget > 0 THEN budget ELSE 0 END), 0), 2) AS utilisation_pct,
       ROUND(SUM(CASE WHEN budget <= 0 THEN expenditures ELSE 0 END), 2) AS spend_without_budget
FROM lines
GROUP BY department_name
ORDER BY total_budget DESC;

-- @query: by_expense_category
SELECT expense_name,
       ROUND(SUM(budget), 2) AS total_budget,
       ROUND(SUM(expenditures), 2) AS total_spend,
       ROUND(SUM(expenditures) - SUM(budget), 2) AS net_variance,
       ROUND(100.0 * SUM(CASE WHEN budget > 0 THEN expenditures ELSE 0 END)
             / NULLIF(SUM(CASE WHEN budget > 0 THEN budget ELSE 0 END), 0), 2) AS utilisation_pct
FROM lines
GROUP BY expense_name
HAVING SUM(budget) > 0
ORDER BY ABS(SUM(expenditures) - SUM(budget)) DESC;

-- @query: by_program
SELECT program_name,
       ROUND(SUM(budget), 2) AS total_budget,
       ROUND(SUM(expenditures), 2) AS total_spend,
       ROUND(SUM(expenditures) - SUM(budget), 2) AS net_variance,
       ROUND(100.0 * SUM(CASE WHEN budget > 0 THEN expenditures ELSE 0 END)
             / NULLIF(SUM(CASE WHEN budget > 0 THEN budget ELSE 0 END), 0), 2) AS utilisation_pct
FROM lines
GROUP BY program_name
HAVING SUM(budget) > 0
ORDER BY ABS(SUM(expenditures) - SUM(budget)) DESC;

-- @query: over_budget_lines
SELECT COUNT(*) AS over_budget_lines,
       ROUND(SUM(expenditures - budget), 2) AS overrun_total
FROM lines
WHERE budget > 0 AND expenditures > budget;
