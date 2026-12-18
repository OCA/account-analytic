# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class AccountAnalyticPlan(models.Model):
    _inherit = "account.analytic.plan"

    analytic_plan_level_included = fields.Boolean(
        string="Include in Plan Levels",
        default=True,
        help="If disabled, the analytic lines of the accounts of this plan get "
        "no plan nor plan levels: they are left out of the analytic search "
        "panel and of the grouping by plan levels of the analytic items, and "
        "of the reports built on them (analytic and budget dashboards).",
    )
