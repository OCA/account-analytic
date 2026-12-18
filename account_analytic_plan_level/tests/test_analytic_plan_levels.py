# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase, tagged

from odoo.addons.account_analytic_plan_level.models.account_analytic_line import (
    PLAN_LEVEL_FIELDS,
)


@tagged("post_install", "-at_install")
class TestAnalyticPlanLevels(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Plan = cls.env["account.analytic.plan"]
        # Only the project plan column (account_id) is split into levels
        cls.root, _other_plans = Plan._get_all_plans()
        cls.child = Plan.create({"name": "Levels Child", "parent_id": cls.root.id})
        cls.grandchild = Plan.create(
            {"name": "Levels Grandchild", "parent_id": cls.child.id}
        )
        cls.other_child = Plan.create(
            {"name": "Levels Other Child", "parent_id": cls.root.id}
        )

    def _create_line(self, plan):
        account = self.env["account.analytic.account"].create(
            {"name": f"{plan.name} Account", "plan_id": plan.id}
        )
        return self.env["account.analytic.line"].create(
            {
                "name": f"{plan.name} Line",
                plan._column_name(): account.id,
                "amount": -10.0,
            }
        )

    def _get_levels(self, line):
        return [
            line.analytic_plan_level_0_id,
            line.analytic_plan_level_1_id,
            line.analytic_plan_level_2_id,
            line.analytic_plan_level_3_id,
            line.analytic_plan_level_4_id,
        ]

    def test_levels_are_counted_from_root(self):
        Plan = self.env["account.analytic.plan"]
        line = self._create_line(self.grandchild)
        self.assertEqual(
            self._get_levels(line),
            [self.root, self.child, self.grandchild, Plan, Plan],
        )

    def test_root_plan_line_only_fills_root_level(self):
        Plan = self.env["account.analytic.plan"]
        line = self._create_line(self.root)
        self.assertEqual(self._get_levels(line), [self.root, Plan, Plan, Plan, Plan])

    def test_levels_follow_plan_moves(self):
        Plan = self.env["account.analytic.plan"]
        line = self._create_line(self.grandchild)
        self.grandchild.parent_id = self.other_child
        self.assertEqual(
            self._get_levels(line),
            [self.root, self.other_child, self.grandchild, Plan, Plan],
        )

    def test_hidden_plan_has_no_levels(self):
        line = self._create_line(self.grandchild)
        self.grandchild.analytic_plan_level_included = False
        self.assertFalse(line.analytic_plan_id)
        self.assertFalse(line.analytic_plan_level_0_id)

    def test_hidden_plan_updates_lines_of_every_company(self):
        """The lines are recomputed by the ORM, whatever the companies allowed
        to the user who changes the plan."""
        other_company = self.env["res.company"].create({"name": "Levels Company B"})
        account = self.env["account.analytic.account"].create(
            {
                "name": "Shared Account",
                "plan_id": self.grandchild.id,
                "company_id": False,
            }
        )
        self.env.user.company_ids |= other_company
        other_line = (
            self.env["account.analytic.line"]
            .with_company(other_company)
            .create(
                {
                    "name": "Other company line",
                    "account_id": account.id,
                    "company_id": other_company.id,
                }
            )
        )
        user = self.env["res.users"].create(
            {
                "name": "Levels Analytic User",
                "login": "levels_analytic_user",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, (self.env.company + other_company).ids)],
                "groups_id": [
                    (6, 0, self.env.ref("account.group_account_manager").ids),
                    (4, self.env.ref("analytic.group_analytic_accounting").id),
                ],
            }
        )
        # As a user, with record rules, and only the first company active
        self.grandchild.with_user(user).with_context(
            allowed_company_ids=self.env.company.ids
        ).analytic_plan_level_included = False
        self.assertFalse(other_line.analytic_plan_id)
        self.assertFalse(other_line.analytic_plan_level_0_id)

    def test_levels_follow_accounts_moved_to_another_root(self):
        """The analytic account of the lines moves to another column, which
        is not split into levels."""
        line = self._create_line(self.grandchild)
        self.assertEqual(line.analytic_plan_id, self.grandchild)

        line.account_id.plan_id = self.env["account.analytic.plan"].create(
            {"name": "Levels Other Root"}
        )

        self.assertFalse(line.account_id)
        self.assertFalse(line.analytic_plan_id)
        self.assertFalse(line.analytic_plan_level_0_id)

    def test_plan_fields_are_restricted_to_plan_readers(self):
        """The plans of the lines must not be readable by the users who cannot
        read the analytic plans, such as the timesheet ones."""
        user = self.env["res.users"].create(
            {
                "name": "Levels Internal User",
                "login": "levels_internal_user",
                "groups_id": [(6, 0, self.env.ref("base.group_user").ids)],
            }
        )
        fields = self.env["account.analytic.line"].with_user(user).fields_get()
        for fname in ["analytic_plan_id", *PLAN_LEVEL_FIELDS]:
            self.assertNotIn(fname, fields)
