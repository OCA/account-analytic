## 1. Configure Analytic Plans

Each analytic plan can be marked as:

- **Productive**: activity that receives full cost allocation.
- **Reproductive**: supporting activity whose weight must be spread.
- **Not Analyzed**: activity excluded from full cost analysis together with all descendants.

To configure:

1. Go to *Accounting -> Configuration -> Analytic Accounting -> Analytic Plans*.
2. Open a plan.
3. Set **Full Cost Role** to *Productive*, *Reproductive*, or *Not Analyzed*.

Only the accounting administrators can see and change the roles of the plans:
plans are shared by all the companies, so a role change moves costs in all of
them. The other analytic users still see the role of each line and of the
report rows.

Analytic lines derive their full cost role from their analytic account in the
**Full Cost Dimension** of their company (see below). The accounts of the other
dimensions are ignored.

## 2. Configure Company Full Cost Settings

Go to *Accounting -> Configuration -> Settings*, in the **Analytics** block
(with the analytic accounting enabled), and set for the current company:

- **Full Cost Dimension**: the root analytic plan to analyse (the project plan
  when empty)
- **Full Cost Period**
- **Full Cost Window (Days)** (only for the rolling window)
- **Full Cost Weight Basis**

The block also links to the recompute wizard.

The window determines which analytic lines are considered when recomputing plan
weights. The weight basis determines whether those weights come from expenses
or revenue.

## 3. Recompute Multipliers and Amounts

Use *Accounting -> Analytic Accounting -> Recompute Analytic Full Cost*.

Select:

- Company
- Whether analytic lines should also be recomputed

The wizard recomputes the current plan multipliers using today's date and the
company window configuration. If line recomputation is enabled, it then updates
`full_cost_amount` only on analytic lines inside the current full cost window.

Analytic lines outside the current window keep their latest calculated
`full_cost_amount`. This avoids continuously rewriting old operational analytic
figures when today's cost structure changes. To analyse another date or an old
period, use the historical net margin report, which calculates the relevant
window and ratios on the fly without updating stored analytic lines.

## 4. Reporting

Use *Accounting -> Reporting -> Historical Net Margin Analysis* to select an
analysis date. The report calculates the window and multipliers on the fly for
that date; it does not store historical ratios. Grouped by analytic plan, its
measures read as:

- **Direct Margin**: the original amount of the lines, revenue minus the costs
  charged directly to the plan.
- **Net Margin**: the full cost amount of the lines, the direct margin minus
  the support cost allocated to the plan.
- **Allocated Support Cost**: the difference between both. It is negative on
  the productive plans, which receive the support cost, and positive on the
  reproductive ones, whose cost is moved out; it adds up to zero.

The analytic items also show the current values, to analyse them by analytic
account or plan:

- **Net Margin Amount** (`full_cost_amount`): the amount of the line after the
  allocation. Summed by plan, it is the net margin of the plan.
- **Full Cost Role** (`full_cost_role`).

![Analytic items with their net margin amount](../static/description/analytic_items_net_margin.png)

Above, grouped by plan levels: the reproductive plans (*Structure*, *BI Sales*)
end up at zero, their cost is carried by the productive ones (*Odoo Line*, *BI
Projects*), and the total of the net margin amount is still the total amount.
