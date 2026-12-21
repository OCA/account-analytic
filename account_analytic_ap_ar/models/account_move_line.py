# Copyright 2024 ForgeFlow S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import api, models
from odoo.tools import frozendict


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    @api.depends("analytic_distribution")
    def _compute_term_key(self):
        res = super()._compute_term_key()
        move_model = self.env["account.move"]
        for line in self:
            if line.term_key and line.move_id.is_invoice(include_receipts=True):
                line.term_key = frozendict(
                    {
                        **line.term_key,
                        "analytic_distribution": move_model._get_term_analytic_key(
                            line.analytic_distribution
                        ),
                    }
                )
        return res
