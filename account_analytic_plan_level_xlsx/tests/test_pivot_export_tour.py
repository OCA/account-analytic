# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPivotExportTour(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref("base.user_admin").groups_id += cls.env.ref(
            "analytic.group_analytic_accounting"
        )
        Plan = cls.env["account.analytic.plan"]
        root, _other_plans = Plan._get_all_plans()
        plan = Plan.create({"name": "Tour Export Plan", "parent_id": root.id})
        account = cls.env["account.analytic.account"].create(
            {"name": "Tour Export Account", "plan_id": plan.id}
        )
        cls.env["account.analytic.line"].create(
            {"name": "Tour Export", "account_id": account.id, "amount": -10.0}
        )
        cls.action = cls.env["ir.actions.act_window"].create(
            {
                "name": "Plan Level Pivot Export",
                "res_model": "account.analytic.line",
                "view_mode": "pivot",
                "view_id": cls.env.ref("analytic.view_account_analytic_line_pivot").id,
                "domain": "[('name', '=', 'Tour Export')]",
                "context": {
                    "pivot_row_groupby": ["analytic_plan_level_1_id", "account_id"],
                },
            }
        )

    def test_pivot_export_button(self):
        self.start_tour(
            f"/odoo/action-{self.action.id}",
            "analytic_plan_level_xlsx_tour",
            login="admin",
        )
