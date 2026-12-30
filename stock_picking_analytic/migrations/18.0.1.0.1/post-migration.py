# Copyright 2026 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    cr.execute(
        """
        UPDATE stock_picking p
        SET analytic_distribution = NULL
        WHERE p.analytic_distribution IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM stock_move m
                WHERE m.picking_id = p.id
                    AND m.analytic_distribution IS NULL
            )
        """
    )
