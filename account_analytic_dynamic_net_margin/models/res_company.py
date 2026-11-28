# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError

FULL_COST_SETTINGS = {
    "full_cost_plan_id",
    "full_cost_period",
    "full_cost_weight_basis",
    "full_cost_window_days",
}


class ResCompany(models.Model):
    _inherit = "res.company"

    full_cost_period = fields.Selection(
        [
            ("monthly", "Monthly window"),
            ("annual", "Annual window"),
            ("two_years", "Two-year window"),
            ("three_years", "Three-year window"),
            ("rolling", "Rolling window (last N days)"),
            ("fiscal_year", "Current fiscal year"),
        ],
        required=True,
        default="two_years",
        help=(
            "Defines the period used to compute the full cost multiplier for "
            "each analytic plan.\n\n"
            "- Monthly window: uses imputations from the same day of the "
            "previous month up to the reference date.\n"
            "- Annual window: uses imputations from the same day of the "
            "previous year up to the reference date.\n"
            "- Two-year window: uses imputations from the same day two years "
            "before the reference date.\n"
            "- Three-year window: uses imputations from the same day three "
            "years before the reference date.\n"
            "- Rolling window (last N days): uses only imputations in the last "
            "N days, where N is defined in the 'Full Cost Window (Days)' field.\n"
            "- Current fiscal year: uses imputations from the first day of the "
            "fiscal year of the reference date up to the reference date, so "
            "that the full cost of the lines of the year adds up to their "
            "amount."
        ),
    )

    full_cost_weight_basis = fields.Selection(
        [
            ("expenses", "Expenses"),
            ("revenue", "Revenue"),
        ],
        required=True,
        default="expenses",
        help=(
            "Defines the analytic lines that weight the productive plans and "
            "carry the cost of the reproductive ones.\n\n"
            "- Expenses: the reproductive cost is spread proportionally to the "
            "expenses of the productive plans and added to them.\n"
            "- Revenue: the reproductive cost is spread proportionally to the "
            "revenue of the productive plans and deducted from it."
        ),
    )

    full_cost_plan_id = fields.Many2one(
        comodel_name="account.analytic.plan",
        string="Full Cost Dimension",
        domain=[("parent_id", "=", False)],
        help=(
            "Analytic dimension (root analytic plan) whose plans are analysed: "
            "the cost of its reproductive plans is spread over its productive "
            "ones. The analytic accounts of the other dimensions are ignored. "
            "When empty, the project plan is used."
        ),
    )

    full_cost_window_days = fields.Integer(
        string="Full Cost Window (Days)",
        default=365,
        help=(
            "Number of days to look back when computing the full cost "
            "multiplier, "
            "only used when the method is set to 'Rolling window'.\n\n"
            "For example, with 90 days the system will calculate the "
            "multiplier based on imputations in the last 90 days before the "
            "reference date."
        ),
    )

    @api.constrains("full_cost_window_days")
    def _check_full_cost_window_days(self):
        if any(company.full_cost_window_days <= 0 for company in self):
            raise ValidationError(
                self.env._("The full cost window must be of at least one day.")
            )

    def _get_full_cost_plan(self):
        """Root analytic plan of the dimension analysed for the company."""
        self.ensure_one()
        project_plan, _other_plans = self.env["account.analytic.plan"]._get_all_plans()
        return self.full_cost_plan_id or project_plan

    def write(self, vals):
        res = super().write(vals)
        if "full_cost_plan_id" in vals:
            # The role of the lines depends on the dimension
            line_model = self.env["account.analytic.line"].sudo()
            lines = line_model.search([("company_id", "in", self.ids)])
            self.env.add_to_compute(line_model._fields["full_cost_role"], lines)
        if FULL_COST_SETTINGS & set(vals):
            self.env["account.analytic.plan"]._schedule_full_cost_recompute(self)
        return res
