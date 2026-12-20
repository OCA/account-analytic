This module replaces the spreadsheet export of the pivot views of
`account_analytic_plan_level` (the Analytic Items pivot and any pivot using the
`analytic_plan_level_pivot` view) with one that keeps what the screen shows.

## Exported spreadsheet

- A header block with the title of the table, who exported it and when, the
  analytic plans it is filtered on (from the search panel and the search
  facets) and the period covered by the exported data.
- The plan level rows shaded by depth, with the same colors as on the screen,
  and the totals and first level rows in bold.
- Frozen header rows and first column, and numbers formatted as amounts.

Texts are never written as spreadsheet formulas, even when an analytic plan or
account name starts with `=`.

## Extending the export

The standard pivot export of Odoo is written as a single method that cannot be
extended piece by piece, so this module has its own route, which writes the
table with the same layout. Its controller (`AnalyticPivotExporter`) can be
extended to add lines to the header block (`_get_export_info`) or to change how
the period is computed (`_get_export_period`).
