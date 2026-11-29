# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tools.sql import column_exists, create_column


def pre_init_hook(env):
    """Fill the revenue and expenses of the existing analytic lines in SQL:
    computing them record by record is slow on large databases."""
    cr = env.cr
    if column_exists(cr, "account_analytic_line", "amount_revenue"):
        return
    create_column(cr, "account_analytic_line", "amount_revenue", "numeric")
    create_column(cr, "account_analytic_line", "amount_expense", "numeric")
    cr.execute(
        """
        UPDATE account_analytic_line
           SET amount_revenue = GREATEST(amount, 0),
               amount_expense = LEAST(amount, 0)
        """
    )
