# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestMultipliers(NetMarginCase):
    def test_multipliers_are_computed_per_company(self):
        other_company = self.env["res.company"].create({"name": "Other Company"})
        root = self._create_plan("Multi Company Root")
        productive = self._create_plan("Multi Company Productive", parent=root)
        overhead = self._create_plan(
            "Multi Company Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account(
            "Multi Company Productive", productive
        )
        overhead_account = self._create_account("Multi Company Overhead", overhead)
        line = self._create_line("Company productive", productive_account, -100.0)
        self._create_line("Company overhead", overhead_account, -100.0)

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        self.Plan._recompute_full_cost_multipliers(
            company=other_company,
            date_to=self.reference_date,
        )
        line._recompute_full_cost_amount()

        self.assertAlmostEqual(productive.full_cost_multiplier, 2.0)
        self.assertAlmostEqual(
            productive.with_company(other_company).full_cost_multiplier, 1.0
        )
        self.assertAlmostEqual(line.full_cost_amount, -200.0)

    def test_zero_productive_weight_uses_neutral_multiplier(self):
        root = self._create_plan("Zero Weight Root")
        productive = self._create_plan("Zero Weight Productive", parent=root)
        overhead = self._create_plan(
            "Zero Weight Overhead", full_cost_role="reproductive", parent=root
        )
        overhead_account = self._create_account("Zero Weight Overhead", overhead)
        overhead_line = self._create_line("Overhead only", overhead_account, -100.0)

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        overhead_line._recompute_full_cost_amount()

        self.assertAlmostEqual(root.full_cost_multiplier, 1.0)
        self.assertAlmostEqual(productive.full_cost_multiplier, 1.0)
        self.assertAlmostEqual(overhead.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(overhead_line.full_cost_amount, 0.0)

    def test_lines_outside_reference_period_are_ignored(self):
        root = self._create_plan("Monthly Root")
        productive = self._create_plan("Monthly Productive", parent=root)
        overhead = self._create_plan(
            "Monthly Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Monthly Productive", productive)
        overhead_account = self._create_account("Monthly Overhead", overhead)

        current_line = self._create_line(
            "Current productive", productive_account, -100.0
        )
        self._create_line(
            "Old productive",
            productive_account,
            -900.0,
            line_date=date(2025, 4, 14),
        )
        self._create_line("Current overhead", overhead_account, -100.0)
        self._create_line(
            "Old overhead",
            overhead_account,
            -900.0,
            line_date=date(2025, 4, 14),
        )
        self.company.full_cost_period = "monthly"

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        current_line._recompute_full_cost_amount()

        self.assertAlmostEqual(root.full_cost_multiplier, 2.0)
        self.assertAlmostEqual(productive.full_cost_multiplier, 2.0)
        self.assertAlmostEqual(current_line.full_cost_amount, -200.0)

    def test_full_cost_multiplier_includes_direct_productive_plan_weight(self):
        root = self._create_plan("Full Cost Root")
        child = self._create_plan("Full Cost Child", parent=root)
        overhead = self._create_plan(
            "Full Cost Overhead", full_cost_role="reproductive", parent=root
        )

        root_account = self._create_account("Root Direct Work", root)
        child_account = self._create_account("Child Direct Work", child)
        overhead_account = self._create_account("Root Overhead", overhead)

        root_line = self._create_line("Root direct cost", root_account, -100.0)
        child_line = self._create_line("Child direct cost", child_account, -300.0)
        overhead_line = self._create_line("Overhead cost", overhead_account, -100.0)
        positive_line = self._create_line(
            "Positive analytic amount", child_account, 50.0
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines = root_line + child_line + overhead_line + positive_line
        lines._recompute_full_cost_amount()

        self.assertAlmostEqual(root.full_cost_multiplier, 1.25)
        self.assertAlmostEqual(child.full_cost_multiplier, 1.25)
        self.assertAlmostEqual(overhead.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(root_line.full_cost_amount, -125.0)
        self.assertAlmostEqual(child_line.full_cost_amount, -375.0)
        self.assertAlmostEqual(overhead_line.full_cost_amount, 0.0)
        self.assertAlmostEqual(positive_line.full_cost_amount, 50.0)

    def test_not_analyzed_branch_is_excluded_with_all_descendants(self):
        root = self._create_plan("Root")
        productive = self._create_plan("Productive", parent=root)
        reproductive = self._create_plan(
            "Reproductive", full_cost_role="reproductive", parent=root
        )
        ignored = self._create_plan(
            "Ignored", full_cost_role="not_analyzed", parent=root
        )
        ignored_child = self._create_plan("Ignored Child", parent=ignored)

        productive_account = self._create_account("Productive", productive)
        reproductive_account = self._create_account("Reproductive", reproductive)
        ignored_account = self._create_account("Ignored", ignored)
        ignored_child_account = self._create_account("Ignored Child", ignored_child)

        productive_line = self._create_line(
            "Productive cost", productive_account, -100.0
        )
        reproductive_line = self._create_line(
            "Reproductive cost", reproductive_account, -100.0
        )
        ignored_line = self._create_line("Ignored cost", ignored_account, -500.0)
        ignored_child_line = self._create_line(
            "Ignored child cost", ignored_child_account, -700.0
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines = productive_line + reproductive_line + ignored_line + ignored_child_line
        lines._recompute_full_cost_amount()

        self.assertAlmostEqual(root.full_cost_multiplier, 2.0)
        self.assertAlmostEqual(productive.full_cost_multiplier, 2.0)
        self.assertAlmostEqual(reproductive.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(ignored.full_cost_multiplier, 1.0)
        self.assertAlmostEqual(ignored_child.full_cost_multiplier, 1.0)
        self.assertAlmostEqual(productive_line.full_cost_amount, -200.0)
        self.assertAlmostEqual(reproductive_line.full_cost_amount, 0.0)
        self.assertAlmostEqual(ignored_line.full_cost_amount, -500.0)
        self.assertAlmostEqual(ignored_child_line.full_cost_amount, -700.0)

    def test_full_cost_uses_dynamic_plan_columns(self):
        service_root = self._create_plan("Service Root")
        service_productive = self._create_plan(
            "Service Productive", parent=service_root
        )
        service_overhead = self._create_plan(
            "Service Overhead", full_cost_role="reproductive", parent=service_root
        )
        ignored_root = self._create_plan(
            "Ignored Dimension", full_cost_role="not_analyzed"
        )
        ignored_child = self._create_plan("Ignored Child", parent=ignored_root)

        service_productive_account = self._create_account(
            "Service Productive", service_productive
        )
        service_overhead_account = self._create_account(
            "Service Overhead", service_overhead
        )
        ignored_account = self._create_account("Ignored", ignored_child)

        productive_line = self._create_multidimensional_line(
            "Service productive cost",
            service_productive_account + ignored_account,
            -100.0,
        )
        overhead_line = self._create_multidimensional_line(
            "Service overhead cost",
            service_overhead_account + ignored_account,
            -50.0,
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        productive_line._recompute_full_cost_amount()
        overhead_line._recompute_full_cost_amount()

        self.assertAlmostEqual(service_root.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(service_productive.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(service_overhead.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(ignored_root.full_cost_multiplier, 1.0)
        self.assertAlmostEqual(ignored_child.full_cost_multiplier, 1.0)
        self.assertEqual(productive_line.full_cost_role, "productive")
        self.assertEqual(overhead_line.full_cost_role, "reproductive")
        self.assertAlmostEqual(productive_line.full_cost_amount, -150.0)
        self.assertAlmostEqual(overhead_line.full_cost_amount, 0.0)

    def test_full_cost_multiplier_can_be_weighted_by_revenue(self):
        self.company.full_cost_weight_basis = "revenue"
        root = self._create_plan("Revenue Root")
        productive = self._create_plan("Revenue Productive", parent=root)
        overhead = self._create_plan(
            "Revenue Overhead", full_cost_role="reproductive", parent=root
        )

        productive_account = self._create_account("Revenue Productive", productive)
        overhead_account = self._create_account("Revenue Overhead", overhead)

        productive_revenue = self._create_line(
            "Productive revenue", productive_account, 200.0
        )
        productive_expense = self._create_line(
            "Productive expense", productive_account, -1000.0
        )
        overhead_revenue = self._create_line("Overhead revenue", overhead_account, 20.0)
        overhead_expense = self._create_line(
            "Overhead expense", overhead_account, -120.0
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines = (
            productive_revenue
            + productive_expense
            + overhead_revenue
            + overhead_expense
        )
        lines._recompute_full_cost_amount()

        # The net overhead cost (100) is half of the productive revenue (200):
        # the revenue carries it, the expenses are left untouched
        self.assertAlmostEqual(root.full_cost_multiplier, 0.5)
        self.assertAlmostEqual(productive.full_cost_multiplier, 0.5)
        self.assertAlmostEqual(overhead.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(productive_revenue.full_cost_amount, 100.0)
        self.assertAlmostEqual(productive_expense.full_cost_amount, -1000.0)
        self.assertAlmostEqual(overhead_revenue.full_cost_amount, 0.0)
        self.assertAlmostEqual(overhead_expense.full_cost_amount, 0.0)
        self.assertAlmostEqual(
            sum(lines.mapped("full_cost_amount")), sum(lines.mapped("amount"))
        )

    def test_revenue_is_spread_proportionally_to_billing(self):
        self.company.full_cost_weight_basis = "revenue"
        root = self._create_plan("Billing Root")
        big = self._create_plan("Billing Big", parent=root)
        small = self._create_plan("Billing Small", parent=root)
        overhead = self._create_plan(
            "Billing Overhead", full_cost_role="reproductive", parent=root
        )
        big_line = self._create_line(
            "Big billing", self._create_account("Billing Big", big), 1000.0
        )
        small_line = self._create_line(
            "Small billing", self._create_account("Billing Small", small), 100.0
        )
        self._create_line(
            "Overhead", self._create_account("Billing Overhead", overhead), -110.0
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        (big_line + small_line)._recompute_full_cost_amount()

        # Billing ten times more bears ten times more overhead
        self.assertAlmostEqual(big_line.full_cost_amount, 900.0)
        self.assertAlmostEqual(small_line.full_cost_amount, 90.0)

    def test_reproductive_net_balance_is_spread(self):
        root = self._create_plan("Net Balance Root")
        productive = self._create_plan("Net Balance Productive", parent=root)
        overhead = self._create_plan(
            "Net Balance Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Net Balance Productive", productive)
        overhead_account = self._create_account("Net Balance Overhead", overhead)
        lines = (
            self._create_line("Productive cost", productive_account, -200.0)
            + self._create_line("Productive revenue", productive_account, 300.0)
            + self._create_line("Overhead cost", overhead_account, -150.0)
            + self._create_line("Overhead revenue", overhead_account, 50.0)
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines._recompute_full_cost_amount()

        # Net overhead cost: 150 - 50 = 100, spread over 200 of expenses
        self.assertAlmostEqual(productive.full_cost_multiplier, 1.5)
        self.assertEqual(lines.mapped("full_cost_amount"), [-300.0, 300.0, 0.0, 0.0])
        self.assertAlmostEqual(
            sum(lines.mapped("full_cost_amount")), sum(lines.mapped("amount"))
        )

    def test_cost_without_base_lines_goes_up_one_level(self):
        root = self._create_plan("Push Up Root")
        worked = self._create_plan("Push Up Worked", parent=root)
        empty = self._create_plan("Push Up Empty", parent=root)
        empty_overhead = self._create_plan(
            "Push Up Empty Overhead", full_cost_role="reproductive", parent=empty
        )
        worked_line = self._create_line(
            "Worked cost", self._create_account("Push Up Worked", worked), -100.0
        )
        overhead_line = self._create_line(
            "Orphan overhead",
            self._create_account("Push Up Empty Overhead", empty_overhead),
            -40.0,
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        (worked_line + overhead_line)._recompute_full_cost_amount()

        # The empty plan has no expenses to carry its overhead, so the root
        # level spreads it over the rest of the plans
        self.assertAlmostEqual(worked.full_cost_multiplier, 1.4)
        self.assertAlmostEqual(worked_line.full_cost_amount, -140.0)
        self.assertAlmostEqual(overhead_line.full_cost_amount, 0.0)

    def test_root_overhead_is_spread_over_productive_expenses_only(self):
        root = self._create_plan("Levels Root")
        loaded = self._create_plan("Levels Loaded", parent=root)
        loaded_overhead = self._create_plan(
            "Levels Loaded Overhead", full_cost_role="reproductive", parent=loaded
        )
        plain = self._create_plan("Levels Plain", parent=root)
        structure = self._create_plan(
            "Levels Structure", full_cost_role="reproductive", parent=root
        )
        lines = (
            self._create_line(
                "Loaded cost", self._create_account("Levels Loaded", loaded), -100.0
            )
            + self._create_line(
                "Loaded overhead",
                self._create_account("Levels Loaded Overhead", loaded_overhead),
                -100.0,
            )
            + self._create_line(
                "Plain cost", self._create_account("Levels Plain", plain), -100.0
            )
            + self._create_line(
                "Structure",
                self._create_account("Levels Structure", structure),
                -100.0,
            )
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines._recompute_full_cost_amount()

        # The structure goes half and half (same productive expenses), and the
        # loaded plan also carries its own overhead
        self.assertAlmostEqual(loaded.full_cost_multiplier, 2.5)
        self.assertAlmostEqual(plain.full_cost_multiplier, 1.5)
        self.assertEqual(lines.mapped("full_cost_amount"), [-250.0, 0.0, -150.0, 0.0])
        self.assertAlmostEqual(
            sum(lines.mapped("full_cost_amount")), sum(lines.mapped("amount"))
        )

    def test_zero_multiplier_is_applied(self):
        """With the revenue basis, a reproductive cost equal to the revenue
        leaves a multiplier of zero, which must not be taken as unset."""
        self.company.full_cost_weight_basis = "revenue"
        root = self._create_plan("Zero Root")
        productive = self._create_plan("Zero Productive", parent=root)
        overhead = self._create_plan(
            "Zero Overhead", full_cost_role="reproductive", parent=root
        )
        revenue = self._create_line(
            "Zero revenue", self._create_account("Zero Productive", productive), 100.0
        )
        self._create_line(
            "Zero overhead", self._create_account("Zero Overhead", overhead), -100.0
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company, date_to=self.reference_date
        )
        revenue._recompute_full_cost_amount()

        self.assertAlmostEqual(productive.full_cost_multiplier, 0.0)
        self.assertAlmostEqual(revenue.full_cost_amount, 0.0)

    def test_dimension_moved_under_another_plan(self):
        """The dimension is chosen among the root plans, but it can be moved
        under another plan afterwards."""
        root = self._create_plan("Moved Dimension")
        productive = self._create_plan("Moved Productive", parent=root)
        overhead = self._create_plan(
            "Moved Overhead", full_cost_role="reproductive", parent=root
        )
        self._create_line(
            "Moved base", self._create_account("Moved Productive", productive), -100.0
        )
        self._create_line(
            "Moved overhead", self._create_account("Moved Overhead", overhead), -50.0
        )
        root.parent_id = self.Plan.create({"name": "Dimension Holder"})

        self.Plan._recompute_full_cost_multipliers(
            company=self.company, date_to=self.reference_date
        )

        self.assertAlmostEqual(productive.full_cost_multiplier, 1.5)
