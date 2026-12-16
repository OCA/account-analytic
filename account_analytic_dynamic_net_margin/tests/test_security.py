# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.service.model import get_public_method
from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestSecurity(NetMarginCase):
    def test_full_cost_cannot_be_recomputed_through_rpc(self):
        with self.assertRaises(AttributeError):
            get_public_method(self.Plan, "recompute_full_cost_multipliers")
        with self.assertRaises(AccessError):
            get_public_method(self.Plan, "_recompute_full_cost_multipliers")
        with self.assertRaises(AttributeError):
            get_public_method(self.Line, "recompute_full_cost_amount")
        with self.assertRaises(AccessError):
            get_public_method(self.Line, "_recompute_full_cost_amount")

    def test_full_cost_cannot_be_written_directly(self):
        root = self._create_plan("Forged Root")
        productive = self._create_plan("Forged Productive", parent=root)
        overhead = self._create_plan(
            "Forged Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Forged Productive", productive)
        self._create_line(
            "Forged overhead", self._create_account("Forged Overhead", overhead), -50.0
        )
        self._create_line("Forged base", productive_account, -100.0)
        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        user = self._create_user(
            "forging_analytic_user",
            ["account.group_account_user", "analytic.group_analytic_accounting"],
        )
        line_model = self.Line.with_user(user)
        line = line_model.create(
            {
                "name": "Forged line",
                "date": self.reference_date,
                "company_id": self.company.id,
                root._column_name(): productive_account.id,
                "amount": -10.0,
                "full_cost_amount": -999.0,
            }
        )
        self.assertAlmostEqual(line.full_cost_amount, -15.0)

        forged = {"full_cost_amount": -999.0, "full_cost_multiplier_snapshot": 9.0}
        line.write(forged)
        # The context key of the old recomputation must not open the door
        line.with_context(full_cost_recompute=True).write(forged)

        self.assertAlmostEqual(line.full_cost_amount, -15.0)
        self.assertAlmostEqual(line.full_cost_multiplier_snapshot, 1.5)

    def test_multiplier_cannot_be_written_directly(self):
        plan = self._create_plan("Forged Multiplier")
        multiplier = plan.full_cost_multiplier
        user = self._create_user(
            "forging_plan_user",
            ["account.group_account_manager", "analytic.group_analytic_accounting"],
        )

        plan.with_user(user).write({"full_cost_multiplier": 42.0})

        self.assertAlmostEqual(plan.full_cost_multiplier, multiplier)

    def test_only_account_managers_change_the_plan_roles(self):
        plan = self._create_plan("Managed Role")
        user = self._create_user(
            "role_analytic_user",
            ["account.group_account_user", "analytic.group_analytic_accounting"],
        )
        plan_model = self.Plan.with_user(user)

        with self.assertRaises(AccessError):
            plan_model.browse(plan.id).write({"full_cost_role": "reproductive"})
        # They can still create and move plans, with the default role
        child = plan_model.create({"name": "Managed Child", "parent_id": plan.id})
        self.assertEqual(child.sudo().full_cost_role, "productive")

    def test_plan_role_change_updates_the_lines_of_all_companies(self):
        root = self._create_plan("Shared Root")
        child = self._create_plan("Shared Child", parent=root)
        other_company = self.env["res.company"].create({"name": "Other Company"})
        other_company.full_cost_plan_id = root
        self.env.user.company_ids |= other_company
        account = self.Account.create({"name": "Shared", "plan_id": child.id})
        line = self._create_line("Own line", account, -10.0)
        other_line = self.Line.with_company(other_company).create(
            {
                "name": "Other line",
                "date": self.reference_date,
                "company_id": other_company.id,
                root._column_name(): account.id,
                "amount": -10.0,
            }
        )
        user = self._create_user(
            "role_manager",
            ["account.group_account_manager", "analytic.group_analytic_accounting"],
            self.company + other_company,
        )

        # Only the first company is active
        child.with_user(user).with_context(
            allowed_company_ids=self.company.ids
        ).full_cost_role = "reproductive"

        self.assertEqual(line.full_cost_role, "reproductive")
        self.assertEqual(other_line.full_cost_role, "reproductive")

    def test_historical_report_respects_analytic_line_rules(self):
        root = self._create_plan("Restricted Root")
        productive = self._create_plan("Restricted Productive", parent=root)
        overhead = self._create_plan(
            "Restricted Overhead", full_cost_role="reproductive", parent=root
        )
        visible_line = self._create_line(
            "Visible productive",
            self._create_account("Restricted Productive", productive),
            -100.0,
        )
        hidden_line = self._create_line(
            "Hidden overhead",
            self._create_account("Restricted Overhead", overhead),
            -50.0,
        )
        restricted_group = self.env["res.groups"].create(
            {"name": "Restricted analytic lines"}
        )
        self.env["ir.rule"].create(
            {
                "name": "Hide some analytic lines",
                "model_id": self.env["ir.model"]._get_id("account.analytic.line"),
                "groups": [(4, restricted_group.id)],
                "domain_force": "[('name', '!=', 'Hidden overhead')]",
            }
        )
        user = self.env["res.users"].create(
            {
                "name": "Restricted analytic user",
                "login": "restricted_analytic_user",
                "company_id": self.company.id,
                "company_ids": [(6, 0, self.company.ids)],
                "groups_id": [
                    # No accounting group: their rules would show every line
                    (4, self.env.ref("base.group_user").id),
                    (4, self.env.ref("analytic.group_analytic_accounting").id),
                    (4, restricted_group.id),
                ],
            }
        )
        report = self.Report.with_user(user).with_context(
            full_cost_analysis_date=self.reference_date
        )

        report_lines = report.search([("company_id", "=", self.company.id)])

        self.assertIn(visible_line.id, report_lines.mapped("line_id").ids)
        self.assertNotIn(hidden_line.id, report_lines.mapped("line_id").ids)
        self.assertFalse(report.browse(hidden_line.id).exists())
        # The hidden line still weights the multipliers
        visible = report_lines.filtered(lambda item: item.line_id == visible_line)
        self.assertAlmostEqual(visible.full_cost_amount, -150.0)

    def test_new_plans_take_the_role_of_their_parent(self):
        """Users who cannot set the role can still create plans under a
        reproductive one."""
        overhead = self._create_plan(
            "Inherited Overhead", full_cost_role="reproductive"
        )
        user = self._create_user(
            "role_child_user",
            ["account.group_account_user", "analytic.group_analytic_accounting"],
        )

        child = self.Plan.with_user(user).create(
            {"name": "Inherited Child", "parent_id": overhead.id}
        )

        self.assertEqual(child.sudo().full_cost_role, "reproductive")
