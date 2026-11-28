- The full cost is computed on a single analytic dimension per company. The
  modules of the analytic plan levels (`account_analytic_plan_level` and its
  dashboards) always work on the project plan: when they are installed too,
  keep the project plan as the Full Cost Dimension so that both show the same
  activities.
- The recomputation grows linearly with the number of analytic lines inside
  the window: as an order of magnitude, about 40,000 lines are recomputed in 6
  seconds, so a million lines take a few minutes. It runs at installation and
  in the cron: after a change of a plan role or of the settings, the lines
  show their former full cost until the triggered cron has run.
- Only the accounting administrators can change the role of the plans, but the
  other analytic users can still move plans in the hierarchy, which changes the
  role of a plan placed under a *Not Analyzed* one.
