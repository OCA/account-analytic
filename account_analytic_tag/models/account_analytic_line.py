from odoo import api, fields, models


class AccountAnalyticLine(models.Model):
    _inherit = "account.analytic.line"

    tag_ids = fields.Many2many(
        "account.analytic.tag",
        "account_analytic_line_tag_rel",
        "line_id",
        "tag_id",
        string="Tags",
        bypass_search_access=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        if any("tag_ids" in vals for vals in vals_list) and not self.env[
            "account.analytic.tag"
        ].has_access("read"):
            # Related to https://github.com/odoo/odoo/pull/294433#discussion_r4786005429
            self = self.sudo()
        return super().create(vals_list)
