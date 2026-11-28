# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo.tests import TransactionCase


class NetMarginCase(TransactionCase):
    """Analytic plans, accounts and lines of a dedicated company."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Work on a dedicated company so that demo data (or any other data of
        # the database) does not alter the plan weights.
        cls.company = cls.env["res.company"].create({"name": "Full Cost Company"})
        cls.env.user.company_ids |= cls.company
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                allowed_company_ids=[cls.company.id],
                tracking_disable=True,
            )
        )
        cls.Plan = cls.env["account.analytic.plan"]
        cls.Account = cls.env["account.analytic.account"]
        cls.Line = cls.env["account.analytic.line"]
        cls.Report = cls.env["account.analytic.full.cost.report"]
        cls.reference_date = date(2025, 5, 15)
        cls.company.write(
            {
                "full_cost_period": "annual",
                "full_cost_weight_basis": "expenses",
                "full_cost_window_days": 365,
            }
        )

    def _create_plan(self, name, full_cost_role="productive", parent=False):
        plan = self.Plan.create(
            {
                "name": name,
                "full_cost_role": full_cost_role,
                "parent_id": parent.id if parent else False,
            }
        )
        if not parent and full_cost_role == "productive":
            # A new productive root is the dimension analysed by the tests
            self.company.full_cost_plan_id = plan
        return plan

    def _create_account(self, name, plan):
        return self.Account.create(
            {
                "name": name,
                "plan_id": plan.id,
                "company_id": self.company.id,
            }
        )

    def _create_line(self, name, account, amount, line_date=False):
        return self.Line.create(
            {
                "name": name,
                "date": line_date or self.reference_date,
                "company_id": self.company.id,
                account.plan_id._column_name(): account.id,
                "amount": amount,
            }
        )

    def _get_cron_triggers(self):
        cron = self.env.ref(
            "account_analytic_dynamic_net_margin.ir_cron_analytic_full_cost_daily_lines"
        )
        return self.env["ir.cron.trigger"].search([("cron_id", "=", cron.id)])

    def _create_user(self, login, group_xmlids, companies=None):
        companies = companies or self.company
        return self.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "company_id": companies[0].id,
                "company_ids": [(6, 0, companies.ids)],
                "groups_id": [
                    (6, 0, [self.env.ref(xmlid).id for xmlid in group_xmlids])
                ],
            }
        )

    def _create_multidimensional_line(self, name, accounts, amount):
        values = {
            "name": name,
            "date": self.reference_date,
            "company_id": self.company.id,
            "amount": amount,
        }
        for account in accounts:
            values[account.plan_id._column_name()] = account.id
        return self.Line.create(values)

    def _setup_two_dimensions(self):
        """Two dimensions with a reproductive plan each, and lines crossing
        them. Return the plans of the second dimension and the lines."""
        dim_b = self._create_plan("Dimension B")
        q_productive = self._create_plan("B Productive", parent=dim_b)
        q_overhead = self._create_plan(
            "B Overhead", full_cost_role="reproductive", parent=dim_b
        )
        dim_a = self._create_plan("Dimension A")
        p_productive = self._create_plan("A Productive", parent=dim_a)
        p_overhead = self._create_plan(
            "A Overhead", full_cost_role="reproductive", parent=dim_a
        )
        accounts = {
            plan: self._create_account(plan.name, plan)
            for plan in (p_productive, p_overhead, q_productive, q_overhead)
        }
        lines = self.Line.browse()
        for name, plan_a, plan_b in (
            ("x", p_overhead, q_productive),
            ("y", p_productive, q_productive),
            ("z", p_productive, q_overhead),
        ):
            lines |= self._create_multidimensional_line(
                name, accounts[plan_a] + accounts[plan_b], -100.0
            )
        return dim_a, dim_b, p_productive, q_productive, lines
