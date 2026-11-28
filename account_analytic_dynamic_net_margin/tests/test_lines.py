# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from freezegun import freeze_time

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestLines(NetMarginCase):
    def test_line_without_analyzed_plan_keeps_original_amount(self):
        line = self.Line.new(
            {
                "name": "No analytic plan",
                "date": self.reference_date,
                "company_id": self.company.id,
                "amount": -42.0,
            }
        )

        line._recompute_full_cost_amount()

        self.assertEqual(line.full_cost_role, "not_analyzed")
        self.assertAlmostEqual(line.full_cost_amount, -42.0)

    def test_new_line_uses_current_multiplier(self):
        root = self._create_plan("Create Root")
        productive = self._create_plan("Create Productive", parent=root)
        overhead = self._create_plan(
            "Create Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Create Productive", productive)
        overhead_account = self._create_account("Create Overhead", overhead)
        self._create_line("Create productive", productive_account, -100.0)
        self._create_line("Create overhead", overhead_account, -50.0)
        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )

        new_line = self._create_line("New productive", productive_account, -10.0)
        self.assertAlmostEqual(new_line.full_cost_amount, -15.0)
        self.assertAlmostEqual(new_line.full_cost_multiplier_snapshot, 1.5)

        new_line.amount = -20.0
        self.assertAlmostEqual(new_line.full_cost_amount, -30.0)

        new_line.write({root._column_name(): overhead_account.id})
        self.assertEqual(new_line.full_cost_role, "reproductive")
        self.assertAlmostEqual(new_line.full_cost_amount, 0.0)

    def test_plan_role_change_updates_line_role(self):
        root = self._create_plan("Role Change Root")
        child = self._create_plan("Role Change Child", parent=root)
        line = self._create_line(
            "Role change line", self._create_account("Role Change", child), -10.0
        )
        self.assertEqual(line.full_cost_role, "productive")

        root.full_cost_role = "not_analyzed"
        self.assertEqual(line.full_cost_role, "not_analyzed")

        root.full_cost_role = "productive"
        child.full_cost_role = "reproductive"
        self.assertEqual(line.full_cost_role, "reproductive")

    def test_productive_plan_cannot_be_child_of_reproductive_plan(self):
        overhead = self._create_plan("Parent Overhead", full_cost_role="reproductive")

        with self.assertRaises(ValidationError):
            self._create_plan("Invalid Productive Child", parent=overhead)

    def test_parent_cannot_become_reproductive_with_productive_children(self):
        root = self._create_plan("Constraint Root")
        self._create_plan("Constraint Productive Child", parent=root)

        with self.assertRaises(ValidationError):
            root.full_cost_role = "reproductive"

    def test_moving_an_account_updates_its_lines(self):
        root = self._create_plan("Moved Account Root")
        productive = self._create_plan("Moved Account Productive", parent=root)
        overhead = self._create_plan(
            "Moved Account Overhead", full_cost_role="reproductive", parent=root
        )
        account = self._create_account("Moved Account", productive)
        line = self._create_line("Moved account line", account, -10.0)
        self.assertEqual(line.full_cost_role, "productive")

        account.plan_id = overhead

        self.assertEqual(line.full_cost_role, "reproductive")
        self.assertAlmostEqual(line.full_cost_amount, 0.0)

    def test_role_change_recomputes_the_multipliers(self):
        root = self._create_plan("Scheduled Root")
        productive = self._create_plan("Scheduled Productive", parent=root)
        other = self._create_plan("Scheduled Other", parent=root)
        self._create_line(
            "Scheduled base",
            self._create_account("Scheduled Productive", productive),
            -100.0,
        )
        self._create_line(
            "Scheduled other", self._create_account("Scheduled Other", other), -50.0
        )
        self.env["ir.cron.trigger"].search([]).unlink()

        with freeze_time(self.reference_date):
            other.full_cost_role = "reproductive"

        self.assertAlmostEqual(productive.full_cost_multiplier, 1.5)
        self.assertTrue(self._get_cron_triggers())
