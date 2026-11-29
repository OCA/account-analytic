This module gives an overview of the analytic accounting of the company, month
by month, with the revenue and the expenses of every analytic plan.

## Revenue and expenses

Analytic lines get two stored measures, **Revenue** (the amount when it is
positive) and **Expenses** (the amount when it is negative, kept negative), so
that revenue and expenses can be shown side by side and add up to the amount.

## Reports

- **Accounting > Reporting > Monthly Analytics**: a pivot with the whole
  project plan hierarchy down to the analytic accounts in rows, the months in
  columns, and the revenue, expenses and amount as measures, with the totals of
  every level of the hierarchy. It relies on the plan levels of
  `account_analytic_plan_level`, so the levels a branch does not reach are
  skipped and the plan rows are shaded by depth.
- An **Analytics** spreadsheet dashboard, in the Finance section of the
  Dashboards app: key figures (revenue, expenses, result and margin), revenue
  and expenses by month, the result by line (first level of the project plan),
  the monthly result by line, and the analytic accounts with the highest
  expenses and revenue. It can be filtered by period and by line.

## Personnel cost

The plan level reports count the personnel cost only once, when it reaches the
analytic accounting both through the payroll entries and the valued
timesheets. The **Personnel Cost in Plan Level Reports** setting of the company
chooses which one is kept; the other one is left out:

- **Accounting** (default): the payroll entries carry the personnel cost. Only
  the analytic lines with a financial account are counted: the timesheets, and
  any other analytic line without one, are left out.
- **Timesheets**: the timesheets carry the personnel cost. The analytic lines
  of the **Payroll accounts to ignore** (the financial accounts of the payroll
  entries) are left out.
- **All analytic lines**: nothing is left out.

The setting only affects the plan level reports: Monthly Analytics, the
Analytics dashboard and, with `account_budget_oca_plan_level_dashboard`,
Budget vs Actual. The analytic items and the other reports count every analytic
line.
