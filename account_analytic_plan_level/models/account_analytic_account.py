# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from .account_analytic_line import PLAN_LEVEL_FIELDS


class AccountAnalyticAccount(models.Model):
    _inherit = "account.analytic.account"

    def write(self, vals):
        lines = self.env["account.analytic.line"]
        if "plan_id" in vals:
            # Moving an account to another root plan moves its lines to
            # another column in SQL: the ORM no longer finds them through
            # account_id to recompute their plan. Collect them before, as
            # superuser to get the lines of all the companies, as the ORM
            # does for the dependencies; nothing is read back to the user.
            lines = lines.sudo().search([("account_id", "in", self.ids)])
        res = super().write(vals)
        for fname in ["analytic_plan_id", *PLAN_LEVEL_FIELDS]:
            self.env.add_to_compute(lines._fields[fname], lines)
        return res
