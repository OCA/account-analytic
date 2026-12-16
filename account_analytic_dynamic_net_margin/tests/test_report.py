# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date
from unittest.mock import patch

from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestReport(NetMarginCase):
    def test_historical_report_uses_analysis_date_window(self):
        self.company.write(
            {
                "full_cost_period": "rolling",
                "full_cost_window_days": 31,
            }
        )
        root = self._create_plan("Report Root")
        productive = self._create_plan("Report Productive", parent=root)
        overhead = self._create_plan(
            "Report Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account("Report Productive", productive)
        overhead_account = self._create_account("Report Overhead", overhead)

        april_productive = self._create_line(
            "April productive",
            productive_account,
            -100.0,
            line_date=date(2025, 4, 14),
        )
        self._create_line(
            "April overhead",
            overhead_account,
            -50.0,
            line_date=date(2025, 4, 14),
        )
        may_productive = self._create_line(
            "May productive",
            productive_account,
            -100.0,
            line_date=date(2025, 5, 15),
        )
        self._create_line(
            "May overhead",
            overhead_account,
            -50.0,
            line_date=date(2025, 5, 15),
        )

        report = self.Report.with_context(
            full_cost_analysis_date=self.reference_date
        ).search([("company_id", "=", self.company.id)])
        report_line = report.filtered(lambda item: item.line_id == may_productive)

        self.assertNotIn(april_productive.id, report.mapped("line_id").ids)
        self.assertIn(may_productive.id, report.mapped("line_id").ids)
        self.assertEqual(report_line.window_start, date(2025, 4, 15))
        self.assertAlmostEqual(report_line.full_cost_amount, -150.0)

    def test_historical_analysis_wizard_opens_selected_date_report(self):
        root = self._create_plan("Analysis Wizard Root")
        productive = self._create_plan("Analysis Wizard Productive", parent=root)
        overhead = self._create_plan(
            "Analysis Wizard Overhead", full_cost_role="reproductive", parent=root
        )
        productive_account = self._create_account(
            "Analysis Wizard Productive", productive
        )
        overhead_account = self._create_account("Analysis Wizard Overhead", overhead)
        productive_line = self._create_line(
            "Analysis wizard productive", productive_account, -100.0
        )
        self._create_line("Analysis wizard overhead", overhead_account, -50.0)
        wizard = self.env["account.analytic.full.cost.analysis.wizard"].create(
            {
                "company_id": self.company.id,
                "analysis_date": self.reference_date,
            }
        )

        action = wizard.action_open_report()

        self.assertEqual(action["res_model"], "account.analytic.full.cost.report")
        self.assertEqual(action["domain"], [("company_id", "=", self.company.id)])
        report_line = (
            self.Report.with_context(**action["context"])
            .search(action["domain"])
            .filtered(lambda item: item.line_id == productive_line)
        )
        self.assertEqual(report_line.analysis_date, self.reference_date)
        self.assertAlmostEqual(report_line.full_cost_amount, -150.0)

    def test_historical_report_uses_company_period_configuration(self):
        self.company.full_cost_period = "annual"
        root = self._create_plan("Configured Period Root")
        productive = self._create_plan("Configured Period Productive", parent=root)
        overhead = self._create_plan(
            "Configured Period Overhead",
            full_cost_role="reproductive",
            parent=root,
        )
        productive_account = self._create_account(
            "Configured Period Productive", productive
        )
        overhead_account = self._create_account("Configured Period Overhead", overhead)
        self._create_line(
            "April productive",
            productive_account,
            -100.0,
            line_date=date(2025, 4, 15),
        )
        self._create_line(
            "April overhead",
            overhead_account,
            -100.0,
            line_date=date(2025, 4, 15),
        )
        may_line = self._create_line(
            "May productive",
            productive_account,
            -100.0,
            line_date=self.reference_date,
        )
        report_line = self.Report.with_context(
            full_cost_analysis_date=self.reference_date
        ).search([("line_id", "=", may_line.id)])

        self.assertAlmostEqual(report_line.full_cost_amount, -150.0)

    def test_historical_report_matches_stored_full_cost(self):
        root = self._create_plan("Deep Root")
        line_a = self._create_plan("Deep Line A", parent=root)
        line_a_projects = self._create_plan("Deep A Projects", parent=line_a)
        line_a_overhead = self._create_plan(
            "Deep A Overhead", full_cost_role="reproductive", parent=line_a
        )
        structure = self._create_plan(
            "Deep Structure", full_cost_role="reproductive", parent=root
        )
        tags = self._create_plan("Deep Tags", full_cost_role="not_analyzed")
        tag = self._create_plan("Deep Tag", parent=tags)

        accounts = {
            plan: self._create_account(plan.name, plan)
            for plan in (line_a, line_a_projects, line_a_overhead, structure, tag)
        }
        lines = (
            self._create_line("A direct", accounts[line_a], -50.0)
            + self._create_multidimensional_line(
                "A project with tag",
                accounts[line_a_projects] + accounts[tag],
                -100.0,
            )
            + self._create_line("A overhead", accounts[line_a_overhead], -50.0)
            + self._create_line("Structure", accounts[structure], -75.0)
            + self._create_line("Tag only", accounts[tag], -30.0)
            + self._create_line("Revenue", accounts[line_a_projects], 500.0)
        )

        self.Plan._recompute_full_cost_multipliers(
            company=self.company,
            date_to=self.reference_date,
        )
        lines._recompute_full_cost_amount()
        report = self.Report.with_context(
            full_cost_analysis_date=self.reference_date
        ).search([("line_id", "in", lines.ids)])

        # The rates of the levels add up: root 75 / 150, line A 50 / 150
        self.assertAlmostEqual(root.full_cost_multiplier, 1.5)
        self.assertAlmostEqual(line_a.full_cost_multiplier, 1.5 + 1 / 3)
        self.assertAlmostEqual(line_a_projects.full_cost_multiplier, 1.5 + 1 / 3)
        self.assertEqual(len(report), len(lines))
        for report_line in report:
            line = report_line.line_id
            self.assertEqual(report_line.full_cost_role, line.full_cost_role)
            self.assertAlmostEqual(report_line.full_cost_amount, line.full_cost_amount)
            self.assertAlmostEqual(
                report_line.full_cost_multiplier,
                line.full_cost_multiplier_snapshot,
                places=5,
            )
        # Every cost of the analysed dimension ends up in productive lines
        analysed = lines.filtered(lambda line: line.full_cost_role != "not_analyzed")
        self.assertAlmostEqual(
            sum(
                analysed.filtered(lambda line: line.amount < 0).mapped(
                    "full_cost_amount"
                )
            ),
            -275.0,
        )

    def test_historical_report_only_computes_the_active_companies(self):
        self.env["res.company"].create({"name": "Unrelated Company"})
        plan_class = type(self.Plan)
        compute = plan_class._compute_full_cost_multipliers
        with patch.object(
            plan_class,
            "_compute_full_cost_multipliers",
            autospec=True,
            side_effect=compute,
        ) as mock:
            self.Report.with_context(
                full_cost_analysis_date=self.reference_date
            ).search([])

        self.assertEqual({call.args[1] for call in mock.call_args_list}, {self.company})
