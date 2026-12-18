# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tools import SQL
from odoo.tools.sql import column_exists, create_column

from .models.account_analytic_line import PLAN_LEVEL_FIELDS


def pre_init_hook(env):
    """Fill the plan and the plan levels of the existing analytic lines in
    SQL: computing them record by record is slow on large databases.

    Every plan is included in the plan levels on installation, so the plan of
    a line is the one of its analytic account."""
    cr = env.cr
    if column_exists(cr, "account_analytic_line", "analytic_plan_id"):
        return
    for fname in ["analytic_plan_id", *PLAN_LEVEL_FIELDS]:
        create_column(cr, "account_analytic_line", fname, "int4")
    levels = SQL(", ").join(
        SQL(
            "%s = NULLIF(split_part(plan.parent_path, '/', %s), '')::int4",
            SQL.identifier(fname),
            level + 1,
        )
        for level, fname in enumerate(PLAN_LEVEL_FIELDS)
    )
    cr.execute(
        SQL(
            """
            UPDATE account_analytic_line line
               SET analytic_plan_id = plan.id, %s
              FROM account_analytic_account account
              JOIN account_analytic_plan plan ON plan.id = account.plan_id
             WHERE account.id = line.account_id
            """,
            levels,
        )
    )
