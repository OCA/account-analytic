# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Analytic Plan Levels",
    "summary": "Group and browse analytic items by analytic plan hierarchy level",
    "version": "18.0.1.0.0",
    "category": "Accounting/Analytic",
    "website": "https://github.com/OCA/account-analytic",
    "author": "Coopdevs, Odoo Community Association (OCA)",
    "maintainers": ["QuiJoQuim"],
    "license": "AGPL-3",
    "development_status": "Beta",
    "depends": [
        "account",
    ],
    "data": [
        "views/account_analytic_plan_views.xml",
        "views/account_analytic_line_views.xml",
    ],
    "demo": [
        "demo/account_account_demo.xml",
        "demo/account_analytic_plan_demo.xml",
        "demo/account_analytic_account_demo.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "account_analytic_plan_level/static/src/views/"
            "analytic_plan_level_list_view.esm.js",
        ],
        # Pivot views are lazy loaded
        "web.assets_backend_lazy": [
            "account_analytic_plan_level/static/src/views/"
            "analytic_plan_level_pivot_view.*",
        ],
        "web.assets_tests": [
            "account_analytic_plan_level/static/tests/tours/*.esm.js",
        ],
    },
    "pre_init_hook": "pre_init_hook",
    "installable": True,
    "application": False,
}
