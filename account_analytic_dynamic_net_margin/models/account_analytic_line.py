# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models
from odoo.osv import expression

from .account_analytic_plan import FULL_COST_ROLES

FULL_COST_FNAMES = {"full_cost_amount", "full_cost_multiplier_snapshot"}


class AccountAnalyticLine(models.Model):
    _inherit = "account.analytic.line"

    full_cost_role = fields.Selection(
        FULL_COST_ROLES,
        compute="_compute_full_cost_role",
        store=True,
        readonly=True,
    )
    # Summed by plan, it is the net margin of the plan
    full_cost_amount = fields.Monetary(
        string="Net Margin Amount",
        currency_field="currency_id",
        readonly=True,
        copy=False,
        help="Amount after spreading the cost of the reproductive plans: "
        "zero for reproductive lines, the amount times the analytic plan full "
        "cost multiplier for the expenses (or the revenue, depending on the "
        "weight basis of the company) of productive plans.",
    )
    full_cost_multiplier_snapshot = fields.Float(
        string="Full Cost Multiplier",
        readonly=True,
        copy=False,
    )
    is_in_full_cost_window = fields.Boolean(
        string="Inside Full Cost Window",
        compute="_compute_is_in_full_cost_window",
        search="_search_is_in_full_cost_window",
    )

    @api.model
    def _get_full_cost_trigger_fnames(self):
        return {"amount", "date", "company_id", *self._get_plan_fnames()}

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._recompute_full_cost_amount()
        return lines

    def write(self, vals):
        if not self.env.su:
            # The full cost is only written by its recomputation, as
            # superuser: a context key could be set by any RPC client
            vals = {
                fname: value
                for fname, value in vals.items()
                if fname not in FULL_COST_FNAMES
            }
        res = super().write(vals)
        if set(self._get_plan_fnames()) & set(vals):
            # Plan columns are dynamic, so they cannot be declared in the
            # dependencies of the role.
            self.env.add_to_compute(self._fields["full_cost_role"], self)
        if self._get_full_cost_trigger_fnames() & set(vals):
            self._recompute_full_cost_amount()
        return res

    def _get_full_cost_windows(self):
        """Return {company: (date_from, date_to)} for the current window of
        every allowed company."""
        date_to = fields.Date.context_today(self)
        plan_model = self.env["account.analytic.plan"]
        return {
            company: (plan_model._get_full_cost_period_start(company, date_to), date_to)
            for company in self.env.companies
        }

    def _compute_is_in_full_cost_window(self):
        windows = {
            company.id: window
            for company, window in self._get_full_cost_windows().items()
        }
        for line in self:
            window = windows.get(line.company_id.id)
            line.is_in_full_cost_window = bool(
                window and line.date and window[0] <= line.date <= window[1]
            )

    def _search_is_in_full_cost_window(self, operator, value):
        if operator not in ("=", "!="):
            raise NotImplementedError(self.env._("Unsupported operator %s", operator))
        domain = expression.OR(
            [
                [
                    ("company_id", "=", company.id),
                    ("date", ">=", date_from),
                    ("date", "<=", date_to),
                ]
                for company, (date_from, date_to) in (
                    self._get_full_cost_windows().items()
                )
            ]
        )
        positive = (operator == "=") == bool(value)
        return domain if positive else ["!", *domain]

    @api.depends("account_id")
    def _compute_full_cost_role(self):
        for line in self:
            line.full_cost_role = line._get_full_cost_role()

    def _get_full_cost_plan(self):
        """Analytic plan of the line in the analysed dimension of its company,
        if it is analysed."""
        self.ensure_one()
        plan_model = self.env["account.analytic.plan"]
        fname = self.company_id._get_full_cost_plan()._column_name()
        plan = self[fname].plan_id if fname in self._fields else plan_model
        if not plan or plan._is_excluded_from_full_cost():
            return plan_model
        return plan

    def _get_full_cost_role(self):
        self.ensure_one()
        plan = self._get_full_cost_plan()
        return plan.full_cost_role if plan else "not_analyzed"

    @api.model
    def _get_full_cost_base_domain(self, company):
        """Domain of the lines that carry the full cost load: they weight the
        productive plans and get the multipliers applied."""
        if company.full_cost_weight_basis == "revenue":
            return [("amount", ">", 0)]
        return [("amount", "<", 0)]

    def _is_full_cost_base_line(self):
        self.ensure_one()
        if self.company_id.full_cost_weight_basis == "revenue":
            return self.amount > 0
        return self.amount < 0

    def _get_full_cost_values(self):
        self.ensure_one()
        base_amount = self.amount or 0.0
        plan = self._get_full_cost_plan().with_company(self.company_id)
        if not plan:
            return base_amount, 1.0
        if plan.full_cost_role == "reproductive":
            # The whole balance of the reproductive plans is spread over the
            # productive ones
            return 0.0, 0.0
        if not self._is_full_cost_base_line():
            return base_amount, 1.0
        multiplier = plan.full_cost_multiplier
        return base_amount * multiplier, multiplier

    def _recompute_full_cost_amount(self):
        # As superuser: the full cost is only written here (see write()), and
        # it depends on the roles of the plans, which only the account
        # managers can read
        lines_by_values = defaultdict(lambda: self.sudo().browse())
        for line in self.sudo():
            amount, multiplier = line._get_full_cost_values()
            if (
                line.currency_id.compare_amounts(line.full_cost_amount, amount)
                or line.full_cost_multiplier_snapshot != multiplier
            ):
                lines_by_values[(amount, multiplier)] |= line
        for (amount, multiplier), lines in lines_by_values.items():
            lines.write(
                {
                    "full_cost_amount": amount,
                    "full_cost_multiplier_snapshot": multiplier,
                }
            )
