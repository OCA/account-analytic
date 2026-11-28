This module computes the **net margin** of the analytic activities: it spreads
the cost of the supporting activities over the activities that produce value,
following the **full cost** method, and stores the result on the analytic lines.

It is **dynamic**: there are no allocation keys to define nor maintain. The
weight of each activity is taken from its own analytic lines in a sliding time
window, and a daily cron keeps the allocation up to date.

- The direct margin of an activity is the sum of the `amount` of its analytic
  lines: its revenue minus its direct costs.
- Its net margin is the sum of their `full_cost_amount`: the direct margin
  minus the share of the support costs allocated to the activity.

Analytic plans are classified as productive, reproductive (supporting), or not
analyzed. In management accounting terms, productive plans are main cost
centres and reproductive plans are auxiliary (support) cost centres.

## How Full Cost Is Determined

The cost of the reproductive plans is spread over the productive ones,
proportionally to their **base lines**: their expenses or their revenue,
depending on the company weight basis (see below). Billing ten times more, or
spending ten times more, means bearing ten times more of the reproductive cost.

For each company and reference date, the module:

1. Selects the computation window according to the company settings.
2. Computes, for each analytic plan, the amount of its base lines and the net
   cost of all its lines (expenses minus revenue), from the analytic account of
   the lines in the analysed dimension.
3. At each productive plan, computes a rate: the net cost of its reproductive
   child branches divided by the base lines of its productive branch. When a
   productive plan has no base lines below it, its reproductive cost goes up to
   the parent level.
4. Adds the rates of the plan and all its ancestors.
5. Stores the resulting multiplier on the analytic plan: `1 + rate` when the
   base lines are expenses (the cost grows), `1 - rate` when they are revenue
   (the margin shrinks).

For each analytic line, the module stores its full cost amount:

- lines linked to reproductive plans: `0.0`, whatever their sign, because their
  whole balance is redistributed over productive branches;
- base lines of productive plans: `amount * product(plan_full_cost_multipliers)`;
- any other line: its original amount.

The full cost amounts of the analysed lines therefore add up to their original
amounts: the reproductive cost is moved, never created nor lost.

Plans marked as **Not Analyzed** and every descendant below them are completely
excluded from the computation. Their analytic lines keep their original amount.

## One Analytic Dimension

Since Odoo 17, each root analytic plan is a dimension with its own analytic
account column on the analytic lines. The computation is done on a single
dimension per company, the **Full Cost Dimension** (the project plan by
default): only the analytic account of the lines in that dimension is taken
into account, and the accounts of the other dimensions are ignored.

Spreading several dimensions at once would multiply their multipliers on the
lines crossing them, and the support costs would no longer add up. Changing the
dimension of a company recomputes the role of its lines, and their full cost
as described below.

## Configurable Time Window

The company parameter **Full Cost Period** controls the default look-back
window used to calculate plan weights. The default is the two-year window.
When the period is set to rolling, **Full Cost Window (Days)** defines the
number of days to look back.

Examples:

- Two-year window: full cost based on the same date two years earlier.
- Three-year window: full cost based on the same date three years earlier.
- Monthly window: full cost based on the same date one month earlier.
- Rolling window = 180 days: full cost based on the last six months.
- Current fiscal year: full cost based on the fiscal year of the reference date,
  from its first day. Every line of the year is valued with the same
  multipliers, so the full cost of the year adds up to its amount.

## Weight Basis

The company setting **Full Cost Weight Basis** defines the base lines, which
both weight the productive plans and carry the reproductive cost:

- **Expenses**: analytic lines with negative amount. The reproductive cost is
  added to the expenses of the productive plans.
- **Revenue**: analytic lines with positive amount. The reproductive cost is
  deducted from the revenue of the productive plans, as a percentage of their
  billing.

## Recalculation

On installation, the full cost of the analytic lines inside the current window
of every company is computed. Lines outside the window keep their original
amount.

A daily cron recomputes recent analytic lines.

Computing the multipliers is fast (two grouped queries per company); rewriting
the full cost of every line is the slow part. So when the role or the parent of
a plan changes, or the full cost settings of a company, the multipliers are
recomputed at once and the cron is triggered to update the lines in the
background, a few moments later.

A wizard allows recomputing multipliers and analytic line full cost amounts for a
company, useful when analytic entries are backdated or the weights of the plans
change significantly.

Operational recalculation only updates analytic lines inside the current
full cost window. Lines outside that window keep their latest calculated
`full_cost_amount`. This is intentional: once an entry falls outside the active
calculation window, its operational value is treated as a stable historical
result instead of being continuously rewritten by later cost structures. For
historical analysis at another date, use the historical net margin report; it
calculates the applicable window and ratios on the fly without changing stored
analytic lines.
