from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def copy(self, default=None):
        # Related to https://github.com/odoo/odoo/pull/294433#discussion_r4786005429
        if not self.env["account.analytic.tag"].has_access("read"):
            self = self.sudo()
        return super().copy(default)
