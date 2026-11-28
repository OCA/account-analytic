# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from freezegun import freeze_time

from odoo import fields
from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestSettings(NetMarginCase):
    def test_recompute_defaults_to_environment_company_and_today(self):
        today = fields.Date.context_today(self.Plan)
        root = self._create_plan("Default Recompute Root")
        productive = self._create_plan("Default Recompute Productive", parent=root)
        overhead = self._create_plan(
            "Default Recompute Overhead",
            full_cost_role="reproductive",
            parent=root,
        )
        productive_account = self._create_account(
            "Default Recompute Productive", productive
        )
        overhead_account = self._create_account("Default Recompute Overhead", overhead)
        productive_line = self._create_line(
            "Default recompute productive",
            productive_account,
            -100.0,
            line_date=today,
        )
        self._create_line(
            "Default recompute overhead",
            overhead_account,
            -50.0,
            line_date=today,
        )

        self.Plan._recompute_full_cost_multipliers(
            company=False,
            date_to=False,
        )
        productive_line._recompute_full_cost_amount()

        self.assertAlmostEqual(root.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(productive_line.full_cost_amount, -150.0)

    def test_wizard_default_get_sets_company(self):
        values = self.env["account.analytic.full.cost.recompute.wizard"].default_get(
            ["company_id"]
        )

        self.assertEqual(values["company_id"], self.company.id)

    def test_wizard_recomputes_multipliers_and_lines(self):
        today = fields.Date.context_today(self.Plan)
        root = self._create_plan("Wizard Root")
        productive = self._create_plan("Wizard Productive", parent=root)
        overhead = self._create_plan(
            "Wizard Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Wizard Productive", productive)
        overhead_account = self._create_account("Wizard Overhead", overhead)
        productive_line = self._create_line(
            "Wizard productive",
            productive_account,
            -80.0,
            line_date=today,
        )
        self._create_line(
            "Wizard overhead",
            overhead_account,
            -40.0,
            line_date=today,
        )

        wizard = self.env["account.analytic.full.cost.recompute.wizard"].create(
            {
                "company_id": self.company.id,
                "recompute_lines": True,
            }
        )

        self.assertEqual(
            wizard.action_recompute(), {"type": "ir.actions.act_window_close"}
        )
        self.assertAlmostEqual(root.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(productive_line.full_cost_amount, -120.0)

    def test_wizard_can_recompute_only_multipliers(self):
        today = fields.Date.context_today(self.Plan)
        root = self._create_plan("Wizard Multiplier Root")
        productive = self._create_plan("Wizard Multiplier Productive", parent=root)
        overhead = self._create_plan(
            "Wizard Multiplier Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account(
            "Wizard Multiplier Productive", productive
        )
        overhead_account = self._create_account("Wizard Multiplier Overhead", overhead)
        productive_line = self._create_line(
            "Wizard multiplier productive",
            productive_account,
            -100.0,
            line_date=today,
        )
        self._create_line(
            "Wizard multiplier overhead",
            overhead_account,
            -100.0,
            line_date=today,
        )

        wizard = self.env["account.analytic.full.cost.recompute.wizard"].create(
            {
                "company_id": self.company.id,
                "recompute_lines": False,
            }
        )

        wizard.action_recompute()

        self.assertAlmostEqual(root.full_cost_multiplier, 2.0)
        # The line keeps the amount computed at creation time
        self.assertAlmostEqual(productive_line.full_cost_amount, -100.0)

    def test_settings_are_stored_on_the_company(self):
        settings = self.env["res.config.settings"].create(
            {
                "full_cost_period": "fiscal_year",
                "full_cost_weight_basis": "revenue",
            }
        )
        settings.execute()

        self.assertEqual(self.company.full_cost_period, "fiscal_year")
        self.assertEqual(self.company.full_cost_weight_basis, "revenue")

    def test_only_the_analysed_dimension_is_spread(self):
        dim_a, _dim_b, p_productive, q_productive, lines = self._setup_two_dimensions()
        self.assertEqual(self.company.full_cost_plan_id, dim_a)

        self.Plan._recompute_full_cost(self.company, date_to=self.reference_date)

        # The overhead of A (x) is spread over the productive lines of A (y
        # and z); the overhead of dimension B is not analysed.
        self.assertAlmostEqual(p_productive.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(q_productive.full_cost_multiplier, 1.0)
        self.assertEqual(
            lines.mapped("full_cost_role"),
            ["reproductive", "productive", "productive"],
        )
        self.assertEqual(lines.mapped("full_cost_amount"), [0.0, -150.0, -150.0])
        # Nothing is created nor lost
        self.assertAlmostEqual(sum(lines.mapped("full_cost_amount")), -300.0)

    def test_changing_the_dimension_recomputes_the_lines(self):
        _dim_a, dim_b, _p_productive, q_productive, lines = self._setup_two_dimensions()
        self.Plan._recompute_full_cost(self.company, date_to=self.reference_date)

        with freeze_time(self.reference_date):
            self.company.full_cost_plan_id = dim_b

            # The roles and the multipliers are updated at once
            self.assertAlmostEqual(q_productive.full_cost_multiplier, 1.5)
            self.assertEqual(
                lines.mapped("full_cost_role"),
                ["productive", "productive", "reproductive"],
            )
            # The amounts of the lines are left to the cron, triggered now
            self.assertTrue(self._get_cron_triggers())
            self.Plan._cron_recompute_full_cost()
        self.assertEqual(lines.mapped("full_cost_amount"), [-150.0, -150.0, 0.0])

    def test_changing_the_settings_schedules_the_recompute(self):
        self.company.full_cost_weight_basis = "revenue"
        self.assertTrue(self._get_cron_triggers())

    def test_empty_dimension_uses_the_project_plan(self):
        self.company.full_cost_plan_id = False
        project_plan, _other_plans = self.Plan._get_all_plans()
        self.assertEqual(self.company._get_full_cost_plan(), project_plan)
