# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    analytic_report_personnel_cost = fields.Selection(
        [
            ("accounting", "Accounting"),
            ("timesheets", "Timesheets"),
            ("all", "All analytic lines"),
        ],
        string="Personnel Cost Source in Plan Level Reports",
        required=True,
        default="accounting",
        help="When the personnel cost reaches the analytic accounting both "
        "through the payroll entries and the valued timesheets, the plan level "
        "reports must count only one of them.\n\n"
        "- Accounting: the payroll entries carry the personnel cost; analytic "
        "lines without financial account, such as the timesheets, are ignored.\n"
        "- Timesheets: the timesheets carry the personnel cost; the analytic "
        "lines of the payroll accounts to ignore are left out.\n"
        "- All analytic lines: nothing is ignored.\n\n"
        "Only the plan level reports are affected: Monthly Analytics, the "
        "Analytics dashboard and, with account_budget_oca_plan_level_dashboard, "
        "Budget vs Actual. The analytic items and the other reports count every "
        "analytic line.",
    )
    analytic_report_personnel_account_ids = fields.Many2many(
        comodel_name="account.account",
        relation="res_company_analytic_report_personnel_account_rel",
        check_company=True,
        string="Payroll Accounts to Ignore",
        help="The analytic lines of these financial accounts (payroll entries) "
        "are left out of the plan level reports, as the timesheets already carry "
        "the personnel cost. "
        "Only the plan level reports are affected: Monthly Analytics, the "
        "Analytics dashboard and, with account_budget_oca_plan_level_dashboard, "
        "Budget vs Actual. The analytic items and the other reports count every "
        "analytic line.",
    )
