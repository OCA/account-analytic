from odoo import api, fields, models
from odoo.fields import Command


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    analytic_tag_ids = fields.Many2many(
        comodel_name="account.analytic.tag",
        string="Analytic Tags",
        bypass_search_access=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        if any("analytic_tag_ids" in vals for vals in vals_list) and not self.env[
            "account.analytic.tag"
        ].has_access("read"):
            # Related to https://github.com/odoo/odoo/pull/294433#discussion_r4786005429
            self = self.sudo()
        return super().create(vals_list)

    def _prepare_analytic_lines(self):
        """Set tags to the records that have the same or no analytical account."""
        vals = super()._prepare_analytic_lines()
        analytic_tag = self.sudo().analytic_tag_ids
        if analytic_tag:
            for val in vals:
                account_id = val.get("account_id")
                if not account_id:
                    account_field_name = next(
                        (key for key in val.keys() if key.startswith("x_plan")), None
                    )
                    account_id = val.get(account_field_name)
                tags = analytic_tag.filtered(
                    lambda x, account_id=account_id: (
                        not x.account_analytic_id
                        or x.account_analytic_id.id == account_id
                    )
                )
                val.update({"tag_ids": [Command.set(tags.ids)]})
        return vals
