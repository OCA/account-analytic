- Only the analytic account column of the main (project) plan, `account_id`,
  is taken into account. Since Odoo 17 each root plan stores its analytic
  account on its own column of the analytic line, so the analytic accounts of
  the other root plans are not reflected in the Analytic Plan field, the search
  panel or the plan levels. By contrast, `account_analytic_dynamic_net_margin`
  lets each company choose the dimension it analyses: when both are installed,
  keep the project plan there so that both show the same activities.
- Up to five levels are available (Root to Level 4).
- Moving an analytic plan in the hierarchy, or including it in the plan levels
  or not, recomputes the plan levels of all the analytic lines of its accounts
  and of the ones of its child plans, which can take a while on large
  databases.
- In Odoo 18.0, a pivot view with a search panel renders its buttons in a
  column of their own, left of the table, because the pivot renderer is not a
  single element (Odoo 19.0 already wraps it). The plan level pivot wraps its
  renderer meanwhile: remove the wrapper when migrating to 19.0, or if Odoo
  fixes it in 18.0 (see the TODO in `analytic_plan_level_pivot_view.xml`).
