# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountAnalyticAccount(models.Model):
    _inherit = "account.analytic.account"

    def write(self, vals):
        res = super().write(vals)
        if "plan_id" in vals:
            # The role and the full cost of a line depend on the plan of its
            # account in the analysed dimension, a dynamic column that cannot
            # be declared in the dependencies. As superuser, as in
            # account.analytic.plan.write(): the lines of all the companies
            # are marked, nothing is read back to the user.
            lines = (
                self.env["account.analytic.line"]
                .sudo()
                .search([("auto_account_id", "in", self.ids)])
            )
            self.env.add_to_compute(lines._fields["full_cost_role"], lines)
            lines._recompute_full_cost_amount()
        return res
