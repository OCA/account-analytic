# Copyright 2018 Brainbean Apps
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.tools.convert import convert_file


def post_init_hook(env):
    env["account.analytic.account"]._parent_store_compute()


def uninstall_hook(env):
    # Reload the analytic action changed by this module: its child_of domain
    # on parent_id would break once this module is uninstalled.
    convert_file(env, "analytic", "views/analytic_line_views.xml", None)
