In many organisations, part of the work produces value for the customers
(projects, services, production lines) and part of it keeps the organisation
running: administration, coordination, infrastructure, shared services or
delivery management. The analytic accounting usually records both, so each
activity shows its **direct margin**: its revenue minus the costs charged
directly to it.

When the support costs are significant, the direct margin is misleading: every
activity can look profitable while the organisation as a whole loses money, and
the activities that use more structure look as good as the ones that use less.
Management accounting answers it with the **full cost** method: the cost of
the support (auxiliary) cost centres is spread over the main ones, so that each
activity shows its **net margin**.

The usual way to spread it relies on allocation keys (hours, surface,
headcount...) that someone has to define and keep up to date, often in a
spreadsheet outside Odoo, and that get outdated as the activity changes. This
module spreads it **dynamically** instead: the weight of each activity is taken
from its own analytic lines over a recent period, so the allocation follows the
real activity with no key to maintain.

Typical uses are project costing and pricing, checking internal rates,
management control, and organisations such as cooperatives and social economy
entities that need to know the real cost of each of their lines of activity.
