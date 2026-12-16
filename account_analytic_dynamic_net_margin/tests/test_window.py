# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import NetMarginCase


@tagged("post_install", "-at_install")
class TestWindow(NetMarginCase):
    def test_full_cost_window_days_must_be_positive(self):
        with self.assertRaises(ValidationError):
            self.company.full_cost_window_days = 0

    def test_full_cost_period_start(self):
        self.company.full_cost_period = "two_years"
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2023, 5, 15),
        )

        self.company.full_cost_period = "annual"
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2024, 5, 15),
        )

        self.company.full_cost_period = "three_years"
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2022, 5, 15),
        )

        self.company.full_cost_period = "monthly"
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2025, 4, 15),
        )

        self.company.write(
            {
                "full_cost_period": "rolling",
                "full_cost_window_days": 10,
            }
        )
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2025, 5, 6),
        )

        self.company.write(
            {
                "full_cost_period": "fiscal_year",
                "fiscalyear_last_month": "12",
                "fiscalyear_last_day": 31,
            }
        )
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2025, 1, 1),
        )

        self.company.write({"fiscalyear_last_month": "6", "fiscalyear_last_day": 30})
        self.assertEqual(
            self.Plan._get_full_cost_period_start(self.company, self.reference_date),
            date(2024, 7, 1),
        )

    def test_full_cost_period_start_at_the_end_of_the_month(self):
        start = self.Plan._get_full_cost_period_start
        self.company.full_cost_period = "annual"
        self.assertEqual(start(self.company, date(2024, 2, 29)), date(2023, 2, 28))
        self.company.full_cost_period = "monthly"
        self.assertEqual(start(self.company, date(2025, 3, 31)), date(2025, 2, 28))
        self.assertEqual(start(self.company, date(2024, 3, 31)), date(2024, 2, 29))
        self.assertEqual(start(self.company, date(2025, 1, 15)), date(2024, 12, 15))

    def test_full_cost_window_search_uses_company_configuration(self):
        self.company.full_cost_period = "annual"
        inside_line = self._create_line(
            "Inside full cost window",
            self._create_account(
                "Inside full cost window",
                self._create_plan("Inside full cost window"),
            ),
            -10.0,
            line_date=fields.Date.context_today(self.Line),
        )
        outside_line = self._create_line(
            "Outside full cost window",
            inside_line._get_analytic_accounts(),
            -10.0,
            line_date=date(2000, 1, 1),
        )

        window_lines = self.Line.search([("is_in_full_cost_window", "=", True)])
        outside_lines = self.Line.search([("is_in_full_cost_window", "=", False)])

        self.assertIn(inside_line, window_lines)
        self.assertNotIn(outside_line, window_lines)
        self.assertIn(outside_line, outside_lines)
        self.assertNotIn(inside_line, outside_lines)
        self.assertTrue(inside_line.is_in_full_cost_window)
        self.assertFalse(outside_line.is_in_full_cost_window)
